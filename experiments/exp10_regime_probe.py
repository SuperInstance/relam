"""exp10 regime probe — is the bistable band episodic?

The payoff RCT needs a history bit that VARIES within the ambient regime.
At nu=1 turbulent, E >> 1e-2 always (prev_bit constant — degenerate
instrument, caught before the RCT burned compute). The bistable band
(nu=4, L=16pi; exp04 hysteresis) should show episodic branch alternation
if perturbations are realistic — and then 'which branch were we on
recently' is exactly the hysteresis-memory bit the RCT wants. Pilot1 saw
only a stable equilibrium (E const 0.345) because tiny 1e-5 seeds fall
into the ordered basin; this probe uses 1e-2 noise and long runs.

Usage: python3 experiments/exp10_regime_probe.py
Writes results/exp10_regime_probe.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sims.ks import KS  # noqa: E402

L = 16 * np.pi
NU = 4.0
T = 60000.0
NOISE = 1e-2
SEEDS = (0, 1, 2, 3)


def main() -> None:
    out = []
    for seed in SEEDS:
        ks = KS(L=L, N=256, h=0.1, seed=seed)
        ks.step(int(400 / ks.h))
        rng = np.random.default_rng(100 + seed)
        ks.v += NOISE * np.fft.fft(rng.standard_normal(256))
        ks.v[0] = 0.0
        rec = {"seed": seed, "t": [], "E": []}
        while ks.t < T:
            ks.step(int(100 / ks.h))
            rec["t"].append(ks.t)
            rec["E"].append(ks.energy())
        E = np.array(rec["E"])
        episodes_turb = int(((E[1:] > 1e-2) & (E[:-1] <= 1e-2)).sum())
        episodes_lam = int(((E[1:] <= 1e-2) & (E[:-1] > 1e-2)).sum())
        print(f"seed {seed}: E range {E.min():.2e}..{E.max():.2e} "
              f"median {np.median(E):.2e} | turbulent episodes {episodes_turb}, "
              f"laminar episodes {episodes_lam}", flush=True)
        out.append({"seed": seed, "E_min": float(E.min()), "E_max": float(E.max()),
                    "E_median": float(np.median(E)),
                    "turb_episodes": episodes_turb, "lam_episodes": episodes_lam,
                    "n_samples": len(E)})
        # subsample series for the JSON (every 10th)
        rec["t"] = rec["t"][::10]
        rec["E"] = rec["E"][::10]
        out[-1]["series"] = rec
    dest = Path("/root/relam/results/exp10_regime_probe.json")
    dest.write_text(json.dumps(out))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
