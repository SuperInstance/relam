"""exp05 — channel capacity across the regime ladder (H5).

Channel: coarse-grained symbol at a probe in the left half of the domain ->
symbol at a probe in the right half, lag tau. The transition P(y|x) is
histogrammed from steady-state trajectories; capacity = Arimoto-Blahut max
over input priors. H5: capacity vs domain size L peaks at the boundary
regime, where information transport is most structured.

Usage: python3 experiments/exp05_capacity.py
Writes results/exp05_capacity.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.capacity import channel_matrix, arimoto_blahut
from relam.entropy import _probs
from relam.transfer import _perm_rank
from sims.ks import KS

LS = {
    "L4pi": (4 * np.pi, 256),
    "L6pi": (6 * np.pi, 256),
    "L8pi": (8 * np.pi, 256),
    "L12pi": (12 * np.pi, 256),
    "L16pi": (16 * np.pi, 256),
    "L32pi": (32 * np.pi, 512),
}
BINS = 5  # fixed-width robust bins for the amplitude symbols
TAUS = (1, 5, 20)


def symbols_from_probe(f: np.ndarray, bins: int = BINS) -> np.ndarray:
    """Fixed-width robust-bin symbols (see WHITESPACE: quantile binning banned)."""
    x = np.asarray(f, dtype=float)
    med = np.median(x)
    mad = np.median(np.abs(x - med)) * 1.4826
    half = 5.0 * (mad if mad > 0 else (x.std() or 1.0))
    edges = np.linspace(med - half, med + half, bins + 1)
    idx = np.searchsorted(edges, x) - 1
    return np.clip(idx, 0, bins - 1)


def main() -> None:
    out = {}
    for tag, (L, N) in LS.items():
        ks = KS(L=L, N=N, h=0.1, seed=5)
        _, F = ks.run(600, sample_every=int(1.0 / ks.h), burn=200)
        a = symbols_from_probe(F[:, N // 4])
        b = symbols_from_probe(F[:, 3 * N // 4])
        rec = {"L": float(L)}
        for tau in TAUS:
            xs, ys = a[:-tau], b[tau:]
            M = channel_matrix(xs, ys, bins=BINS)
            cap, prior = arimoto_blahut(M, tol=1e-10, iters=2000)
            rec[f"cap_tau{tau}"] = float(cap)
            rec[f"prior_tau{tau}"] = [round(float(p), 4) for p in prior]
        # null: shuffled pair (destroys spatial coupling, same marginals)
        rng = np.random.default_rng(0)
        bs = rng.permutation(b)
        M0 = channel_matrix(a[:-1], bs[1:], bins=BINS)
        rec["cap_shuffled"] = float(arimoto_blahut(M0, tol=1e-10, iters=2000)[0])
        out[tag] = rec
        print(tag, {k: round(v, 4) for k, v in rec.items() if isinstance(v, float)}, flush=True)
    dest = Path(__file__).resolve().parent.parent / "results" / "exp05_capacity.json"
    dest.write_text(json.dumps(out, indent=2, default=float))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
