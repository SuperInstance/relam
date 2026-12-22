"""exp10 pilot — choose the marginal-quench operating point for the payoff RCT.

Branches matched turbulent epochs into nu in {40,55,70} arms (400t dwell);
reports per-arm success rate (E<1e-4). The main RCT wants an arm in
(0.2, 0.8) so the history bit has room to move the odds.

Usage: python3 experiments/exp10_pilot.py
Writes results/exp10_pilot.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sims.ks import KS  # noqa: E402

L = 16 * np.pi
ARMS = (70.0, 74.0, 78.0)
DWELL = 400.0            # 1200t quenches are threshold-deterministic in nu
                          # (pilot4: 66/70 fail, 74/80 succeed, all epochs);
                          # at 400t collapse is arrested mid-flight and the
                          # outcome should become state-sensitive
EP_EVERY = 3000.0
N_EPOCHS_PER_SEED = 5
SEEDS = (0, 1, 2, 3)
WARMUP = 2000.0
AMBIENT_NU = 1.0          # robust sustained turbulence at L=16pi; nu=4 with
                          # tiny seeds lands on a stable equilibrium (E const
                          # 0.345 across seeds, all quenches trivially succeed
                          # — pilot 1 caught this branch-selection artifact)


def branch_success(ks: KS, nu: float, dwell: float) -> tuple[bool, float]:
    snap = ks.snapshot()
    ks.set_nu(nu)
    ks.step(int(dwell / ks.h))
    succ = ks.energy() < 1e-4
    ks.restore(snap)
    return succ, ks.t


def main() -> None:
    rng = np.random.default_rng(7)
    records = []
    for seed in SEEDS:
        ks = KS(L=L, N=256, h=0.1, seed=seed)
        ks.set_nu(AMBIENT_NU)
        ks.step(int(WARMUP / ks.h))
        for ep in range(N_EPOCHS_PER_SEED):
            ks.step(int(EP_EVERY / ks.h))
            e0 = ks.energy()
            if e0 < 1e-2:          # want turbulent epochs
                continue
            row = {"seed": seed, "epoch": ep, "E0": e0}
            for nu in ARMS:
                succ, t_end = branch_success(ks, nu, DWELL)
                row[f"succ_nu{int(nu)}"] = bool(succ)
            records.append(row)
            print(f"  seed {seed} ep {ep}: E0={e0:.3f} " +
                  " ".join(f"nu{int(n)}={int(row[f'succ_nu{int(n)}'])}"
                           for n in ARMS), flush=True)
    out = {"L": L, "ambient_nu": AMBIENT_NU, "dwell": DWELL, "arms": ARMS,
           "records": records}
    dest = Path("/root/relam/results/exp10_pilot.json")
    dest.write_text(json.dumps(out, indent=1))
    for nu in ARMS:
        s = np.mean([r[f"succ_nu{int(nu)}"] for r in records]) if records else 0
        print(f"nu={nu}: success {s:.2f} ({sum(r[f'succ_nu{int(nu)}'] for r in records)}/{len(records)})")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
