"""exp09b v2 — rate-capacity tradeoff, on the honest state-enrichment ladder.

v1 sweep used the broken greedy optimizer (all zeros at every dwell). v2
sweeps command dwell DT and, at each dwell, computes the rung-ladder
capacities (A: E-bin, B: +trend, C: +1 history step) with Blahut-Arimoto.

Prediction under test: C(DT) is ~0 at fast dwells (state momentum carries
the next state), rises as the dwell lets the command act, and the history
lift (C-B) appears only at dwells where branch memory survives a full
command epoch.

Usage: python3 experiments/exp09b_rate_sweep.py
Writes results/exp09b_rate_sweep.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import exp09_memory_channel as m  # noqa: E402
from relam.forecast import ba_conditional  # noqa: E402

DTS = (25.0, 100.0, 400.0)
SEEDS = list(range(4))
USES = 250               # commands per seed; t_total = USES * DT


def ladder(pairs, n_s):
    counts = np.zeros((n_s, m.N_X, n_s))
    for s, xi, y in pairs:
        counts[s, xi, y] += 1.0
    P = (counts + m.EPS_SMOOTH)
    P /= P.sum(axis=2, keepdims=True)
    C, _ = ba_conditional(P, iters=400, seed=0)
    return C, int(counts.sum()), int((counts > 0).sum())


def main() -> None:
    out = {"seeds": SEEDS, "uses_per_seed": USES, "L": m.L,
           "nu_ladder": list(m.NU_LADDER), "rates": []}
    for dt in DTS:
        streams = m.collect(seeds=SEEDS, t_total=USES * dt, dt=dt)
        row = {"DT": dt}
        for name, n_s in (("A", m.N_A), ("B", m.N_B), ("C", m.N_C)):
            C, n_tr, sup = ladder(streams[name], n_s)
            row[f"C_{name}"] = float(C)
            row[f"transitions_{name}"] = n_tr
            row[f"supported_{name}"] = sup
        row["lift_trend_bits"] = row["C_B"] - row["C_A"]
        row["lift_history_bits"] = row["C_C"] - row["C_B"]
        out["rates"].append(row)
        print(f"DT={dt:6.0f}t: C_A={row['C_A']:.4f} C_B={row['C_B']:.4f} "
              f"C_C={row['C_C']:.4f} lift_trend={row['lift_trend_bits']:+.4f} "
              f"lift_hist={row['lift_history_bits']:+.4f}", flush=True)
    dest = Path("/root/relam/results/exp09b_rate_sweep.json")
    dest.write_text(json.dumps(out, indent=1))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
