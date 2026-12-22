"""exp09b — rate-capacity tradeoff of the driven transition channel.

exp09's first pass (DT=20t, iid commands) came back ~0 bits/use: at fast
command rates the next state is carried by the state's own momentum —
H(Y|s,x) ~ max entropy, command influence ~0.1 bits/use. The hysteresis
memory (exp04, holds >=50t) can only be *usable* at command dwell times the
flow can actually feel. So: capacity of the same induced-FSC, as a function
of command dwell DT. Prediction: C(DT) rises from ~0 at fast rates toward an
asymptote at slow rates; the C_k2 - C_k1 memory lift appears only where
branch state survives the dwell.

Usage: python3 experiments/exp09b_rate_sweep.py
Writes results/exp09b_rate_sweep.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from relam.forecast import fit_stream, tensor_from, NU_LADDER  # noqa: E402
from exp09_memory_channel import best_rate, N_S, N_X  # noqa: E402

DTS = (25.0, 100.0, 400.0)
SEEDS = list(range(6))
USES = 250          # commands per seed; budget_t = USES * DT
L = 16 * np.pi


def main() -> None:
    rng = np.random.default_rng(0)
    out = {"seeds": SEEDS, "uses_per_seed": USES, "L": L,
           "nu_ladder": list(NU_LADDER), "rates": []}
    for dt in DTS:
        budget = USES * dt
        counts = fit_stream(SEEDS, budget, L, dt=dt)
        P = tensor_from(counts)
        n_tr = int(counts.sum())
        support = int((counts > 0).sum())
        print(f"DT={dt:6.0f}t: transitions={n_tr} supported={support}", flush=True)

        r1, _ = best_rate(P, 1, restarts=4, iters=20, rng=rng)
        r2, _ = best_rate(P, 2, restarts=4, iters=16, rng=rng)
        P_shuf = P[rng.permutation(N_S)]
        r_shuf, _ = best_rate(P_shuf, 2, restarts=4, iters=16, rng=rng)
        row = {
            "DT": dt, "transitions": n_tr, "supported_cells": support,
            "C_k1": float(r1), "C_k2": float(r2),
            "C_shuffled_state": float(r_shuf),
            "memory_lift_bits": float(r2 - r1),
            "state_structure_lift_bits": float(r2 - r_shuf),
        }
        out["rates"].append(row)
        print(f"  C_k1={r1:.4f} C_k2={r2:.4f} C_shuf={r_shuf:.4f} "
              f"lift={r2 - r1:+.4f}", flush=True)
        # keep the DT=400 tensor for the forecast bundle (slow-rate channel
        # is the one with content)
        if dt == max(DTS):
            out["P_slow"] = P.tolist()

    dest = Path("/root/relam/results/exp09b_rate_sweep.json")
    dest.write_text(json.dumps(out, indent=1))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
