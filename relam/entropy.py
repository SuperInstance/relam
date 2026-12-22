"""Entropy estimators: Shannon, Renyi, Tsallis (plug-in, histogram-based).

Discrete plug-in estimator over binned or symbolic data. Plug-in bias is
real and grows with alphabet size / falls with sample size; we keep bins
modest and report the estimator identity alongside every number so results
stay receipts, not vibes.
"""

from __future__ import annotations

import numpy as np

_ALPHABET_CAP = 64  # guard: plug-in entropy beyond this is noise-dominated


def _probs(x: np.ndarray, bins: int | None = None) -> np.ndarray:
    x = np.asarray(x).ravel()
    if np.issubdtype(x.dtype, np.floating):
        # FIXED-WIDTH bins on a robust scale. Quantile binning is rejected:
        # it forces near-uniform marginals by construction and silently
        # erases exactly the heavy-tail structure we are hunting
        # (measured: every regime pinned at H = log2(bins), exp01 v1).
        if bins is None:
            bins = 9
        med = np.median(x)
        mad = np.median(np.abs(x - med)) * 1.4826  # sigma-consistent
        half = 5.0 * (mad if mad > 0 else (x.std() or 1.0))
        edges = np.linspace(med - half, med + half, bins + 1)
        keep = (x >= edges[0]) & (x <= edges[-1])  # out-of-range = tail mass,
        x = np.digitize(x[keep], edges[1:-1])    # reported implicitly
    u = np.unique(x)
    if len(u) > _ALPHABET_CAP:
        raise ValueError(f"alphabet size {len(u)} > cap {_ALPHABET_CAP}")
    counts = np.bincount(x.astype(np.int64))
    p = counts[counts > 0] / counts.sum()
    return p


def shannon(x: np.ndarray, bins: int | None = None, base: float = 2.0) -> float:
    p = _probs(x, bins)
    h = -np.sum(p * np.log(p))
    return float(h / np.log(base))


def renyi(x: np.ndarray, alpha: float = 2.0, bins: int | None = None, base: float = 2.0) -> float:
    if alpha <= 0 or abs(alpha - 1.0) < 1e-9:
        raise ValueError("alpha must be >0 and != 1")
    p = _probs(x, bins)
    h = np.log(np.sum(p**alpha)) / (1.0 - alpha)
    return float(h / np.log(base))


def tsallis(x: np.ndarray, q: float = 2.0, bins: int | None = None, base: float = 2.0) -> float:
    if q <= 0 or abs(q - 1.0) < 1e-9:
        raise ValueError("q must be >0 and != 1")
    p = _probs(x, bins)
    h = (1.0 - np.sum(p**q)) / (q - 1.0)
    return float(h)  # Tsallis is not log-base rescalable; report in natural form


def increments(series: np.ndarray, tau: int = 1) -> np.ndarray:
    s = np.asarray(series, dtype=np.float64)
    return s[tau:] - s[:-tau]
