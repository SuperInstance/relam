"""forecast — turn the empirical transition channel into a live instrument.

The exp09 channel is a generative model P(y | x, s): next (E, dE) state given
the viscosity command x and the current state s. That is enough to FORECAST,
not just measure. Two modes:

  fit    stream controlled KS trajectories, estimate P + the capacity ladder
         policies, save a bundle JSON (same estimator as exp09; that script is
         the batch version, this one is the streaming/incremental version).

  watch  drive a live KS run (or replay a CSV with columns t,E) and at each
         step emit:
           - state s = (E-bin, dE-bin)
           - P(relaminarize within horizon) from the policy-induced chain
           - the capacity-optimal command for the current context
           - cheap live features: probe entropy H(E history), windowed dTE

Usage:
  python3 -m relam.forecast fit    --out results/channel_L16pi.json \
        --seeds 8 --budget 6000 --L 50.265
  python3 -m relam.forecast watch  --bundle results/channel_L16pi.json \
        --horizon 100 --steps 200 --seed 7
  python3 -m relam.forecast watch  --bundle ... --csv path/to/Eseries.csv

CSV replay works for any flow that exposes a cheap energy-like observable —
that is the tooling generality claim (HORIZON W6).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.asymmetry import dte  # noqa: E402
from relam.entropy import shannon  # noqa: E402
from sims.ks import KS  # noqa: E402

# --- channel geometry: MUST match experiments/exp09_memory_channel.py --------
E_EDGES = (1e-4, 1e-2, 0.1, 0.5, 1.5)
D_EDGES = (-1e-3, 1e-3)
N_E, N_D = 6, 3
N_S = N_E * N_D
NU_LADDER = (1.0, 2.0, 5.0, 10.0, 20.0, 40.0, 80.0)
N_X = len(NU_LADDER)
DT = 20.0
EPS_SMOOTH = 0.5
COLLAPSE_MAX_BIN = 1  # E-bin <= 1 counts as relaminarized


def state(e: float, d: float) -> int:
    return int(np.searchsorted(E_EDGES, e)) * N_D + int(np.searchsorted(D_EDGES, d))


def e_bin(s: int) -> int:
    return s // N_D


# --- estimation (mirror of exp09; keep the two in sync) ----------------------
def fit_stream(seeds: list[int], budget_t: float, L: float, dt: float = DT,
               ladder: tuple[float, ...] = NU_LADDER) -> np.ndarray:
    counts = np.zeros((N_S, N_X, N_S))
    for seed in seeds:
        ks = KS(L=L, N=256, h=0.1, seed=seed)
        ks.step(int(400 / ks.h))
        rng = np.random.default_rng(seed)
        e_prev, s_prev = ks.energy(), None
        for _ in range(int(budget_t / dt)):
            xi = int(rng.integers(0, len(ladder)))
            ks.set_nu(ladder[xi])
            ks.step(int(dt / ks.h))
            e = ks.energy()
            s = state(e, (e - e_prev) / dt)
            if s_prev is not None:
                counts[s_prev, xi, s] += 1.0
            s_prev, e_prev = s, e
    return counts


def tensor_from(counts: np.ndarray) -> np.ndarray:
    T = counts + EPS_SMOOTH
    return T / T.sum(axis=2, keepdims=True)


def rate_k1(P: np.ndarray, pol: np.ndarray) -> float:
    px = pol
    joint = np.broadcast_to(px[:, :, None], (N_S, N_X, N_S)) * P
    py = joint.sum(axis=1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        logterm = np.log2(joint / (px[:, :, None] * py))
    # uniform context weighting, same convention as exp09 rate_vec(k=1)
    return float(np.nansum(joint * logterm) / N_S)


def best_policy_k1(P: np.ndarray, restarts: int = 4, iters: int = 20,
                   seed: int = 0) -> np.ndarray:
    """DEPRECATED greedy corner-ascent — kept only so old call-sites fail
    loudly if revived. Deterministic corner policies give I(X;Y|S)=0
    identically; use ba_conditional instead (bug burned 2026-12-23)."""
    raise RuntimeError("best_policy_k1 is broken by design; use ba_conditional")


def fit_policy_k1(P: np.ndarray, iters: int = 300, seed: int = 0) -> np.ndarray:
    _, pol = ba_conditional(P, iters=iters, seed=seed)
    return pol


def ba_conditional(P: np.ndarray, iters: int = 300, seed: int = 0,
                   init: np.ndarray | None = None):
    """Blahut-Arimoto for the state-conditioned achievable rate.

    P: (S, X, Y) channel rows. Maximizes (1/S) * sum_s I(X;Y | s) over
    per-state input policies p(x|s). The greedy corner-ascent version used
    in the first exp09 pass was WRONG: deterministic policies make
    I(X;Y|S) identically zero, so corner descent collapses to 0 bits
    (caught 2026-12-23 when all rungs read 0.0000). BA is the standard
    fix and is the same algorithm family as the cited channel-capacity
    crate — here extended with per-state conditioning.

    Returns (rate_bits_per_use, policy (S,X)).
    """
    rng = np.random.default_rng(seed)
    S, X, Y = P.shape
    pol = init if init is not None else rng.dirichlet(np.ones(X), size=S)
    pol = np.clip(pol, 1e-12, None)
    pol /= pol.sum(axis=1, keepdims=True)
    for _ in range(iters):
        q = np.einsum("sx,sxy->sy", pol, P)          # p(y|s) under policy
        with np.errstate(divide="ignore", invalid="ignore"):
            D = np.einsum("sxy,sxy->sx", P, np.log2(P / q[:, None, :]))
        pol = pol * np.power(2.0, D)
        pol /= pol.sum(axis=1, keepdims=True)
    q = np.einsum("sx,sxy->sy", pol, P)
    with np.errstate(divide="ignore", invalid="ignore"):
        logt = np.log2(P / q[:, None, :])
    joint = np.einsum("sx,sxy->sxy", pol, P)
    mi = np.nansum(joint * logt)
    return float(mi.sum() / S), pol


def rate_of(P: np.ndarray, pol: np.ndarray) -> float:
    """Achievable (1/S) sum_s I(X;Y|s) for a given policy (for reporting)."""
    S = P.shape[0]
    q = np.einsum("sx,sxy->sy", pol, P)
    joint = np.einsum("sx,sxy->sxy", pol, P)
    with np.errstate(divide="ignore", invalid="ignore"):
        logt = np.log2(joint / (pol[:, :, None] * q[:, None, :]))
    return float(np.nansum(joint * logt) / S)


# --- forecasting -------------------------------------------------------------
def collapse_prob_within(P: np.ndarray, pol: np.ndarray, s0: int,
                         horizon_t: float, dt: float = DT) -> float:
    """P(hit an E-bin <= COLLAPSE_MAX_BIN state within horizon_t)."""
    M = np.einsum("sx,sxy->sy", pol, P)      # (S,S) transition under policy
    n = max(1, int(horizon_t / dt))
    dist = np.zeros(N_S)
    dist[s0] = 1.0
    hit = 0.0
    for _ in range(n):
        dist = dist @ M
        m = dist[e_bin(np.arange(N_S)) <= COLLAPSE_MAX_BIN].sum()
        hit += m
        dist[e_bin(np.arange(N_S)) <= COLLAPSE_MAX_BIN] = 0.0  # absorbing
    return float(min(1.0, hit))


def optimal_command(pol: np.ndarray, s: int, ladder: tuple[float, ...] = NU_LADDER) -> float:
    return float(ladder[int(np.argmax(pol[s]))])


# --- live driver -------------------------------------------------------------
def watch(bundle: dict, horizon: float, steps: int, seed: int, L: float,
          csv_path: str | None) -> None:
    P = np.array(bundle["P"])
    pol = np.array(bundle["policy_k1"])
    ladder = tuple(bundle.get("nu_ladder", NU_LADDER))

    if csv_path:
        rows = list(csv.DictReader(open(csv_path)))
        series = [(float(r["t"]), float(r["E"])) for r in rows]
        sim = None
    else:
        sim = KS(L=L, N=256, h=0.1, seed=seed)
        sim.step(int(400 / sim.h))

    print("t | E | state(E,dE) | P(collapse<horizon) | best_cmd | H(win) | dTE(win)")
    e_hist, dte_hist = [], []
    e_prev = None
    for i in range(steps):
        if sim is not None:
            if e_prev is None:
                sim.set_nu(ladder[0])          # baseline turbulence first
            else:
                s_now = state(e_prev, 0.0)
                sim.set_nu(optimal_command(pol, s_now, ladder))
            sim.step(int(DT / sim.h))
            t, e = sim.t, sim.energy()
        else:
            t, e = series[min(i, len(series) - 1)]
        if e_prev is None:
            e_prev, de = e, 0.0
        else:
            de = (e - e_prev) / DT
        s = state(e, de)
        p = collapse_prob_within(P, pol, s, horizon)
        cmd = optimal_command(pol, s, ladder)
        e_hist.append(e)
        dte_val = None
        if len(e_hist) > 60:
            w = np.log10(np.maximum(np.array(e_hist[-120:]), 1e-12))
            dte_val = dte(w[:-1], w[1:], kind="ordinal")
            dte_hist.append(dte_val)
        h = shannon(np.log10(np.maximum(np.array(e_hist[-120:]), 1e-12))) if len(e_hist) > 8 else None
        print(f"{t:8.1f} | {e:9.3e} | {s:2d}({e_bin(s)},{s % N_D}) | "
              f"{p:6.3f} | nu={cmd:5.1f} | "
              f"{h if h is not None else float('nan'):5.2f} | "
              f"{dte_val if dte_val is not None else float('nan'):6.3f}",
              flush=True)
        e_prev = e


def main() -> None:
    ap = argparse.ArgumentParser(prog="relam.forecast")
    sub = ap.add_subparsers(dest="mode", required=True)

    f = sub.add_parser("fit")
    f.add_argument("--out", required=True)
    f.add_argument("--seeds", type=int, default=8)
    f.add_argument("--budget", type=float, default=6000.0)
    f.add_argument("--L", type=float, default=16 * np.pi)

    w = sub.add_parser("watch")
    w.add_argument("--bundle", required=True)
    w.add_argument("--horizon", type=float, default=100.0)
    w.add_argument("--steps", type=int, default=120)
    w.add_argument("--seed", type=int, default=7)
    w.add_argument("--L", type=float, default=16 * np.pi)
    w.add_argument("--csv", default=None)

    a = ap.parse_args()
    if a.mode == "fit":
        counts = fit_stream(list(range(a.seeds)), a.budget, a.L)
        P = tensor_from(counts)
        pol = fit_policy_k1(P)
        C = rate_of(P, pol)
        bundle = {
            "L": a.L, "dt": DT, "nu_ladder": list(NU_LADDER),
            "E_edges": list(E_EDGES), "dE_edges": list(D_EDGES),
            "transitions": int(counts.sum()),
            "supported_cells": int((counts > 0).sum()),
            "C_k1": C, "P": P.tolist(), "policy_k1": pol.tolist(),
        }
        Path(a.out).write_text(json.dumps(bundle, indent=1))
        print(f"bundle -> {a.out}  (transitions={bundle['transitions']}, "
              f"C_k1={C:.4f} bits/use)")
    else:
        bundle = json.loads(Path(a.bundle).read_text())
        watch(bundle, a.horizon, a.steps, a.seed, a.L, a.csv)


if __name__ == "__main__":
    main()
