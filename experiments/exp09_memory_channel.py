"""exp09 v2 — the transition channel WITH MEMORY, done honestly.

v1 (committed earlier tonight) had a fatal optimizer bug: greedy corner-ascent
over per-state input policies. Deterministic corner policies make I(X;Y|S)
identically zero, so every rung collapsed to 0.0000 bits/use (caught when the
DT sweep also returned zeros at dwells where physics says the command moves
E by orders of magnitude). Fixed with Blahut-Arimoto
(relam.forecast.ba_conditional) — the same algorithm family as the cited
channel-capacity crate, here with per-state conditioning.

v2 also fixes the second design flaw: v1's "k=2" gave the POLICY more
context (prev E-bin) but kept the same transition rows, so the memory lift
was structurally capped at zero. The honest ladder enriches the STATE:

  rung A: s = (E-bin)                          6 states
  rung B: s = (E-bin, dE-bin)                  18 states
  rung C: s = (E-bin, dE-bin, Eprev lo/hi)     36 states  (+1 history step)

Each rung is a well-defined empirical channel from the SAME trajectory
stream; the lifts B-A and C-B price the trend observable and one step of
history, in bits.

Usage: python3 experiments/exp09_memory_channel.py
Writes results/exp09_memory_channel.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.forecast import ba_conditional  # noqa: E402
from sims.ks import KS  # noqa: E402

L = 16 * np.pi
N = 256
SEEDS = list(range(4))
T_TOTAL = 100000.0
DT = 100.0
NU_LADDER = (1.0, 2.0, 5.0, 10.0, 20.0, 40.0, 80.0)
N_X = len(NU_LADDER)
EPS_SMOOTH = 0.5

E_EDGES = (1e-4, 1e-2, 0.1, 0.5, 1.5)     # 6 E-bins
D_EDGES = (-1e-3, 1e-3)                    # 3 trend-bins
EP_SPLIT = 1e-2                            # Eprev coarse: below/above
N_E, N_D = 6, 3
N_A, N_B, N_C = N_E, N_E * N_D, N_E * N_D * 2


def eb(e: float) -> int:
    return int(np.searchsorted(E_EDGES, e))


def db(d: float) -> int:
    return int(np.searchsorted(D_EDGES, d))


def pb(e: float) -> int:
    return 1 if e > EP_SPLIT else 0


def collect(seeds=None, t_total=None, dt=None) -> dict:
    """Stream random-command trajectories; return per-rung (s, x, s') lists.

    Epoch n: decision state s_n is read BEFORE command x_n is applied;
    s_{n+1} is read one dwell later. Rung C's extra bit at epoch n+1 is
    split(E[n-1]) — available at record time.
    """
    seeds = SEEDS if seeds is None else seeds
    t_total = T_TOTAL if t_total is None else t_total
    dt = DT if dt is None else dt
    streams = {"A": [], "B": [], "C": []}
    for seed in seeds:
        ks = KS(L=L, N=N, h=0.1, seed=seed)
        ks.step(int(400 / ks.h))
        rng = np.random.default_rng(seed)
        e_hist = [ks.energy()]
        for _ in range(int(t_total / dt)):
            xi = int(rng.integers(0, N_X))
            ks.set_nu(NU_LADDER[xi])
            ks.step(int(dt / ks.h))
            e_hist.append(ks.energy())
            if len(e_hist) < 3:
                continue
            em2, em1, e0 = e_hist[-3], e_hist[-2], e_hist[-1]
            sA = eb(em1)
            sB = sA * N_D + db((em1 - em2) / dt)
            sC = sB * 2 + pb(em2)
            nA = eb(e0)
            nB = nA * N_D + db((e0 - em1) / dt)
            nC = nB * 2 + pb(em1)
            streams["A"].append((sA, xi, nA))
            streams["B"].append((sB, xi, nB))
            streams["C"].append((sC, xi, nC))
        print(f"  seed {seed} done", flush=True)
    return streams


def tensor(n_s: int, pairs) -> tuple[np.ndarray, np.ndarray]:
    counts = np.zeros((n_s, N_X, n_s))
    for s, xi, y in pairs:
        counts[s, xi, y] += 1.0
    T = counts + EPS_SMOOTH
    return T / T.sum(axis=2, keepdims=True), counts


def rung(name: str, n_s: int, pairs) -> dict:
    P, counts = tensor(n_s, pairs)
    C, pol = ba_conditional(P, iters=400, seed=0)
    rng = np.random.default_rng(1)
    P_null = P[rng.permutation(n_s)]
    C_null, _ = ba_conditional(P_null, iters=400, seed=0)
    out = {"states": n_s, "transitions": int(counts.sum()),
           "supported_cells": int((counts > 0).sum()),
           "C": float(C), "C_state_permuted_null": float(C_null)}
    print(f"  rung {name}: C={C:.4f} bits/use  null={C_null:.4f}  "
          f"support={out['supported_cells']}/{counts.size}", flush=True)
    return out, P, pol


def main() -> None:
    streams = collect()
    results = {"L": L, "DT": DT, "seeds": SEEDS, "T_total": T_TOTAL,
               "nu_ladder": list(NU_LADDER),
               "E_edges": list(E_EDGES), "dE_edges": list(D_EDGES),
               "Ep_split": EP_SPLIT}
    bundle_pol = {}
    for name, n_s in (("A", N_A), ("B", N_B), ("C", N_C)):
        r, P, pol = rung(name, n_s, streams[name])
        results[f"rung_{name}"] = r
        results[f"P_{name}"] = P.tolist()
        bundle_pol[name] = pol.tolist()
    results["policy_B"] = bundle_pol["B"]
    results["lift_trend_bits"] = results["rung_B"]["C"] - results["rung_A"]["C"]
    results["lift_history_bits"] = results["rung_C"]["C"] - results["rung_B"]["C"]
    print(f"lift (trend) = {results['lift_trend_bits']:+.4f} bits/use")
    print(f"lift (history) = {results['lift_history_bits']:+.4f} bits/use")
    dest = Path("/root/relam/results/exp09_memory_channel.json")
    dest.write_text(json.dumps(results, indent=1))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
