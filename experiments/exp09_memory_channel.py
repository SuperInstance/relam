"""exp09 — the transition channel WITH MEMORY: capacity of the controlled
Kuramoto–Sivashinsky channel.

exp05 measured a memoryless proxy; the exp04 hysteresis says the real
channel has state. Build the empirical finite-state channel:

    state  s_t  = (E-bin, dE-bin)         # quantized energy + trend
    input  x_t  = nu_t                    # viscosity command (ladder)
    output y_t  = s_{t+1}                 # state observed at receiver

Estimated from random-command trajectories. Capacity ladder:
    C_k = achievable rate with k-step state-conditioned input policies
    C_shuf = same with the state axis permuted (state-conditional structure
             destroyed; input-output coupling survives)
The lift C_2 - C_1 prices one step of channel memory. This is the quantity
no cited toolkit computes: capacity of an empirical induced finite-state
channel from flow data.

Usage: python3 experiments/exp09_memory_channel.py
Writes results/exp09_memory_channel.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sims.ks import KS

L = 16 * np.pi
N = 256
SEEDS = list(range(16))
T_TOTAL = 8000.0
DT = 20.0
HOLD = 20.0
NU_LADDER = (1.0, 2.0, 5.0, 10.0, 20.0, 40.0, 80.0)

E_EDGES = (1e-4, 1e-2, 0.1, 0.5, 1.5)   # 6 E-bins
D_EDGES = (-1e-3, 1e-3)                 # 3 trend-bins
N_E, N_D = 6, 3
N_S = N_E * N_D
N_X = len(NU_LADDER)
EPS_SMOOTH = 0.5


def state(e: float, d: float) -> int:
    return int(np.searchsorted(E_EDGES, e)) * N_D + int(np.searchsorted(D_EDGES, d))


def collect() -> np.ndarray:
    counts = np.zeros((N_S, N_X, N_S))
    for seed in SEEDS:
        ks = KS(L=L, N=N, h=0.1, seed=seed)
        ks.step(int(400 / ks.h))
        rng = np.random.default_rng(seed)
        e_prev, s_prev = ks.energy(), None
        for _ in range(int(T_TOTAL / DT)):
            xi = int(rng.integers(0, N_X))
            ks.set_nu(NU_LADDER[xi])
            ks.step(int(DT / ks.h))
            e = ks.energy()
            s = state(e, (e - e_prev) / DT)
            if s_prev is not None:
                counts[s_prev, xi, s] += 1.0
            s_prev, e_prev = s, e
        print(f"  seed {seed} done", flush=True)
    return counts


def tensor_from(counts: np.ndarray) -> np.ndarray:
    T = counts + EPS_SMOOTH
    return T / T.sum(axis=2, keepdims=True)


def rate_vec(P: np.ndarray, pol: np.ndarray, k: int) -> float:
    """Vectorized achievable rate for state-conditioned policies.

    k=1: pol shape (N_S, N_X)         context = current state
    k=2: pol shape (N_S*N_E, N_X)     context = (current state, prev E-bin)
          contexts sharing a current state see the same transition row, so
          we expand pol to (N_S, N_S, N_X) indexed by (s, e_prev).
    Weighting over contexts: stationary state distribution induced by the
    mean policy, times uniform prev-state (k=2). Disclosed in docs.
    """
    if k == 1:
        px = pol                                    # (S, X)
        rows = np.broadcast_to(px[:, :, None], (N_S, N_X, N_S))
        joint = rows * P                            # (S, X, Y=S)
        py = joint.sum(axis=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            logterm = np.log2(joint / (px[:, :, None] * py))
        mi = np.nansum(joint * logterm)
        pi = 1.0 / N_S
        return float(pi * mi)
    else:
        # pol[c] where c = e_prev * N_S + s  (N_E*N_S contexts per s)
        px = pol.reshape(N_E, N_S, N_X)             # (Eprev, S, X)
        joint = px[:, :, :, None] * P[None]         # (Eprev, S, X, Y)
        py = joint.sum(axis=2, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            logterm = np.log2(joint / (px[:, :, :, None] * py))
        mi = np.nansum(joint * logterm, axis=(2, 3))  # (Eprev, S)
        return float(mi.mean())


def stationary_pi(P: np.ndarray, pol_k1: np.ndarray) -> np.ndarray:
    M = np.einsum("sx,sxy->sy", pol_k1, P)
    M /= M.sum(axis=1, keepdims=True)
    w, v = np.linalg.eig(M.T)
    i = int(np.argmin(np.abs(w - 1.0)))
    pi = np.real(v[:, i])
    return np.abs(pi) / np.abs(pi).sum()


def best_rate(P: np.ndarray, k: int, restarts: int, iters: int, rng) -> tuple[float, list]:
    dim = N_S if k == 1 else N_E * N_S
    best_r, best_p = -1.0, None
    for _ in range(restarts):
        pol = rng.dirichlet(np.ones(N_X), size=dim)
        for _ in range(iters):
            improved = False
            for c in range(dim):
                vals = np.zeros(N_X)
                for x in range(N_X):
                    old = pol[c].copy()
                    pol[c] = 0.0
                    pol[c, x] = 1.0
                    vals[x] = rate_vec(P, pol, k)
                    pol[c] = old
                pol[c] = 0.0
                pol[c, int(np.argmax(vals))] = 1.0
            r = rate_vec(P, pol, k)
            if r > best_r:
                best_r, best_p = r, pol.copy()
                improved = True
            if not improved:
                break
        pol = 0.85 * pol + 0.15 * rng.dirichlet(np.ones(N_X), size=dim)
    return best_r, best_p.tolist()


def main() -> None:
    counts = collect()
    P = tensor_from(counts)
    support = int((counts > 0).sum())
    n_tr = int(counts.sum())
    print(f"transitions observed: {n_tr}, supported cells: {support}/{counts.size}", flush=True)

    rng = np.random.default_rng(0)
    results = {"transitions": n_tr, "supported_cells": support}

    r1, pol1 = best_rate(P, 1, restarts=6, iters=25, rng=rng)
    results["C_k1"] = float(r1)
    results["policy_k1"] = pol1
    print(f"C_k1 = {r1:.4f} bits/use", flush=True)

    r2, pol2 = best_rate(P, 2, restarts=6, iters=20, rng=rng)
    results["C_k2"] = float(r2)
    results["policy_k2"] = pol2
    print(f"C_k2 = {r2:.4f} bits/use", flush=True)

    pi = stationary_pi(P, np.array(pol1))
    results["stationary_state_pi"] = pi.tolist()

    # memory-erased null: permute state axis of the transition tensor
    P_shuf = P[rng.permutation(N_S)]
    r_shuf, _ = best_rate(P_shuf, 2, restarts=6, iters=20, rng=rng)
    results["C_shuffled_state"] = float(r_shuf)
    print(f"C_shuffled(k=2) = {r_shuf:.4f} bits/use")

    results["memory_lift_bits"] = float(r2 - r1)
    results["state_structure_lift_bits"] = float(r2 - r_shuf)
    # full bundle so relam.forecast watch can consume exp09-grade channels
    results["nu_ladder"] = list(NU_LADDER)
    results["E_edges"] = list(E_EDGES)
    results["dE_edges"] = list(D_EDGES)
    results["dt"] = DT
    results["P"] = P.tolist()
    results["seeds"] = SEEDS
    dest = Path("/root/relam/results/exp09_memory_channel.json")
    dest.write_text(json.dumps(results, indent=2))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
