"""exp08 — Fourier-shell TE through the quench (projection-fragility test).

exp03 showed single-probe projections lose the arrow within ~10t. The field's
information content lives in spectral structure; test whether shell-level
time series keep a usable signal through the collapse. Shells are thirds of
the retained band (2/3 rule): low |k|, mid, high. Measure ordinal TE both
directions between shell energies and dTE per shell, sliding windows.

Usage: python3 experiments/exp08_shell_te.py
Writes results/exp08_shell_te.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.asymmetry import dte
from relam.transfer import te
from sims.ks import KS

L = 16 * np.pi
N = 256
SEED = 7
TAU_SAMPLE = 0.5  # time between samples
W = 120  # window in samples (60t)
STRIDE = 10


def shell_series(v: np.ndarray, k: np.ndarray, lo: float, hi: float) -> float:
    m = (np.abs(k) >= lo) & (np.abs(k) < hi)
    return float(np.sum(np.abs(v[m]) ** 2)) / (N * N)


def run_quench(nu: float, T: float = 800.0) -> dict:
    ks = KS(L=L, N=N, h=0.1, seed=SEED)
    ks.step(int(400 / ks.h))  # turbulent steady state at nu=1
    ks.set_nu(nu)
    k = ks.k
    bands = [(0.0, 1.0), (1.0, 2.5), (2.5, N / 3.0)]
    names = ["low", "mid", "high"]
    series = {n: [] for n in names}
    n_steps = int(T / TAU_SAMPLE)
    for _ in range(n_steps):
        ks.step(int(TAU_SAMPLE / ks.h))
        for n, (lo, hi) in zip(names, bands):
            series[n].append(shell_series(ks.v, k, lo, hi))
    t_ax = np.arange(n_steps) * TAU_SAMPLE

    def win_stat(fn, a, b=None):
        out = []
        for s in range(0, len(a) - W, STRIDE):
            wa = a[s : s + W]
            wb = b[s : s + W] if b is not None else None
            try:
                out.append(float(fn(wa, wb)))
            except Exception:
                out.append(None)
        return out

    low, mid, high = (np.log10(np.asarray(series[n]) + 1e-300) for n in names)
    return {
        "nu": nu,
        "t_windows": [round(float(t_ax[s + W // 2]), 1) for s in range(0, n_steps - W, STRIDE)],
        "dTE_low": win_stat(lambda a, _: dte(a[:-1], a[1:], kind="ordinal"), low),
        "dTE_mid": win_stat(lambda a, _: dte(a[:-1], a[1:], kind="ordinal"), mid),
        "dTE_high": win_stat(lambda a, _: dte(a[:-1], a[1:], kind="ordinal"), high),
        "TE_low_to_high": win_stat(lambda a, b: te(a[:-1], b[1:], kind="ordinal"), low, high),
        "TE_high_to_low": win_stat(lambda a, b: te(b[:-1], a[1:], kind="ordinal"), low, high),
    }


def main() -> None:
    out = {}
    for nu in (80.0, 40.0):
        out[f"nu{nu:.0f}"] = run_quench(nu)
        r = out[f"nu{nu:.0f}"]
        def _f(xs):
            vs = [x for x in xs if x is not None]
            return (round(min(vs), 3), round(max(vs), 3)) if vs else None
        print(f"nu={nu}: dTE_low {_f(r['dTE_low'])} dTE_mid {_f(r['dTE_mid'])} "
              f"dTE_high {_f(r['dTE_high'])} TE_l2h {_f(r['TE_low_to_high'])} "
              f"TE_h2l {_f(r['TE_high_to_low'])}", flush=True)
    dest = Path(__file__).resolve().parent.parent / "results" / "exp08_shell_te.json"
    dest.write_text(json.dumps(out, indent=2, default=float))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
