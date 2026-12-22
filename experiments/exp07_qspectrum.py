"""exp07 — Tsallis/Rényi q-spectrum across the regime ladder.

Intermittency prediction: burst-gap coexistence at the boundary regime
weights the tails of the increment distribution, which q > 1 entropy
measures are designed to expose. Compute H(q) on probe increments for
q in [0.5, 4]; the q-curvature at q=1 (slope of H vs q) is the tail-weight
marker. H6: |dH/dq| at q=1 peaks at the boundary.

Usage: python3 experiments/exp07_qspectrum.py
Writes results/exp07_qspectrum.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.entropy import increments, _probs, renyi, tsallis
from sims.ks import KS

LS = {
    "L4pi": (4 * np.pi, 256),
    "L6pi": (6 * np.pi, 256),
    "L8pi": (8 * np.pi, 256),
    "L12pi": (12 * np.pi, 256),
    "L16pi": (16 * np.pi, 256),
    "L32pi": (32 * np.pi, 512),
}
QS = [0.5, 0.75, 1.5, 2.0, 3.0, 4.0]
QEPS = 1e-3  # finite difference around q=1


def slope_at_1(x: np.ndarray, kind: str) -> float:
    def H(q):
        if abs(q - 1.0) < 1e-9:
            from relam.entropy import shannon
            return shannon(x)
        return renyi(x, q) if kind == "renyi" else tsallis(x, q)

    return float((H(1.0 + QEPS) - H(1.0 - QEPS)) / (2 * QEPS))


def main() -> None:
    out = {}
    for tag, (L, N) in LS.items():
        ks = KS(L=L, N=N, h=0.1, seed=5)
        _, F = ks.run(600, sample_every=int(1.0 / ks.h), burn=200)
        inc_t = increments(F[:, N // 4])
        inc_s = np.diff(F[-1])
        rec = {"L": float(L)}
        for name, x in (("time", inc_t), ("space", inc_s)):
            rec[f"renyi_{name}"] = {str(q): renyi(x, q) for q in QS}
            rec[f"tsallis_{name}"] = {str(q): tsallis(x, q) for q in QS}
            rec[f"slope_renyi_{name}_q1"] = slope_at_1(x, "renyi")
            rec[f"slope_tsallis_{name}_q1"] = slope_at_1(x, "tsallis")
        out[tag] = rec
        print(tag, "slopes:",
              f"renyi_t={rec['slope_renyi_time_q1']:.4f}",
              f"tsallis_t={rec['slope_tsallis_time_q1']:.4f}",
              f"renyi_s={rec['slope_renyi_space_q1']:.4f}",
              f"tsallis_s={rec['slope_tsallis_space_q1']:.4f}", flush=True)
    dest = Path(__file__).resolve().parent.parent / "results" / "exp07_qspectrum.json"
    dest.write_text(json.dumps(out, indent=2, default=float))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
