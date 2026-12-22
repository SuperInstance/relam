"""exp08b — laminar control for the shell-dTE claim.

exp08 shows dTE_high ~ -0.9 persisting to t=765 after a quench. Before
claiming the arrow rides the whole collapse, measure the same statistic on
a LAMINAR control: same L, same nu, but a state that never went turbulent.
If laminar dTE_high is also ~ -0.9, the late-window number is an artifact
floor (ordinal TE on near-zero residual structure), and only the early
windows carry the event signal.

Usage: python3 experiments/exp08b_laminar_control.py
Writes results/exp08b_laminar_control.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.asymmetry import dte
from sims.ks import KS

L = 16 * np.pi
N = 256
TAU_SAMPLE = 0.5
W = 120
STRIDE = 10


def shell_dte_series(v0: np.ndarray, nu: float, T: float = 800.0) -> dict:
    ks = KS(L=L, N=N, h=0.1, seed=3)
    ks.v = v0.copy()
    ks.set_nu(nu)
    k = ks.k
    hi = (np.abs(k) >= 2.5) & (np.abs(k) < N / 3.0)
    lo = (np.abs(k) < 1.0)
    hi_s, lo_s, ts = [], [], []
    for _ in range(int(T / TAU_SAMPLE)):
        ks.step(int(TAU_SAMPLE / ks.h))
        hi_s.append(float(np.sum(np.abs(ks.v[hi]) ** 2)) / (N * N))
        lo_s.append(float(np.sum(np.abs(ks.v[lo]) ** 2)) / (N * N))
        ts.append(ks.t)
    hi_s = np.log10(np.asarray(hi_s) + 1e-300)
    lo_s = np.log10(np.asarray(lo_s) + 1e-300)

    def slide(a):
        out = []
        for s in range(0, len(a) - W, STRIDE):
            try:
                out.append(float(dte(a[s : s + W - 1], a[s + 1 : s + W], kind="ordinal")))
            except Exception:
                out.append(None)
        return out

    return {
        "t_windows": [round(ts[s + W // 2], 1) for s in range(0, len(hi_s) - W, STRIDE)],
        "dTE_high": slide(hi_s),
        "dTE_low": slide(lo_s),
        "E_final": float(ks.energy()),
    }


def main() -> None:
    out = {}
    # control 1: quench an already-laminar field (decayed KS output)
    ks = KS(L=L, N=N, h=0.1, seed=7)
    ks.step(int(400 / ks.h))
    ks.set_nu(80.0)
    ks.step(int(800 / ks.h))  # fully decayed; E < 1e-4
    out["laminar"] = shell_dte_series(ks.v, 80.0)
    vals = [x for x in out["laminar"]["dTE_high"] if x is not None]
    print(f"laminar-control: E_final={out['laminar']['E_final']:.2e} "
          f"dTE_high min={min(vals):.3f} max={max(vals):.3f} "
          f"dTE_low min={min(v for v in out['laminar']['dTE_low'] if v is not None):.3f}")
    # control 2: turbulent baseline (no quench, nu=1 throughout)
    ks2 = KS(L=L, N=N, h=0.1, seed=7)
    ks2.step(int(400 / ks.h))
    out["turbulent_baseline"] = shell_dte_series(ks2.v, 1.0)
    vals2 = [x for x in out["turbulent_baseline"]["dTE_high"] if x is not None]
    print(f"turbulent-baseline: E_final={out['turbulent_baseline']['E_final']:.3f} "
          f"dTE_high min={min(vals2):.3f} max={max(vals2):.3f} "
          f"dTE_low min={min(v for v in out['turbulent_baseline']['dTE_low'] if v is not None):.3f}")
    dest = Path(__file__).resolve().parent.parent / "results" / "exp08b_laminar_control.json"
    dest.write_text(json.dumps(out, indent=2))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
