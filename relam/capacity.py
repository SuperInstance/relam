"""Layer 2/3: discrete channel capacity via Arimoto-Blahut.

Treats a binned source X (state at point/time A) and binned sink Y (state
at B) as a discrete memoryless channel p(y|x); iterates the input
distribution toward the capacity-achieving one. A memoryless upper bound
on a system that really has memory — stated as such wherever we cite it.
"""

from __future__ import annotations

import numpy as np


def channel_matrix(x, y, bins=8) -> np.ndarray:
    """P(y|x) as a row-normalized matrix.

    If x,y are integer symbol sequences with <= bins distinct values, use
    them directly (caller's coarse-graining is authoritative). Otherwise
    fall back to fixed-width robust bins (quantile binning is banned for
    tail-sensitive work — see docs/WHITESPACE.md).
    """
    xs = np.asarray(x).ravel()
    ys = np.asarray(y).ravel()
    ux = np.unique(xs)
    uy = np.unique(ys)
    if len(ux) <= bins and np.issubdtype(xs.dtype, np.integer) and len(uy) <= bins:
        ix = {v: i for i, v in enumerate(ux)}
        iy = {v: i for i, v in enumerate(uy)}
        P = np.zeros((len(ux), len(uy)))
        for a, b in zip(xs, ys):
            P[ix[a], iy[b]] += 1.0
        P /= P.sum(axis=1, keepdims=True) + 1e-300
        return P
    medx, madx = np.median(xs), np.median(np.abs(xs - np.median(xs))) * 1.4826
    medy, mady = np.median(ys), np.median(np.abs(ys - np.median(ys))) * 1.4826
    hx = 5.0 * (madx if madx > 0 else (xs.std() or 1.0))
    hy = 5.0 * (mady if mady > 0 else (ys.std() or 1.0))
    ex = np.linspace(medx - hx, medx + hx, bins + 1)
    ey = np.linspace(medy - hy, medy + hy, bins + 1)
    xi = np.clip(np.searchsorted(ex, xs) - 1, 0, bins - 1)
    yi = np.clip(np.searchsorted(ey, ys) - 1, 0, bins - 1)
    P = np.zeros((bins, bins))
    for a, b in zip(xi, yi):
        P[a, b] += 1.0
    P /= P.sum(axis=1, keepdims=True) + 1e-300
    return P


def arimoto_blahut(P: np.ndarray, iters: int = 300, tol: float = 1e-10) -> tuple[float, np.ndarray]:
    """Capacity (bits) of discrete channel P(y|x) + achieving input dist."""
    n_in = P.shape[0]
    p = np.full(n_in, 1.0 / n_in)
    cap = 0.0
    for _ in range(iters):
        q = p @ P                      # output dist
        r = P / (q[None, :] + 1e-300)  # likelihood ratios
        D = np.sum(P * np.log2(r + 1e-300), axis=1)
        new_p = p * 2.0**D
        s = new_p.sum()
        cap_new = np.log2(s)
        new_p /= s
        if abs(cap_new - cap) < tol:
            cap = cap_new; p = new_p; break
        cap, p = cap_new, new_p
    return float(cap), p


def capacity_bits(x, y, bins=8) -> float:
    P = channel_matrix(x, y, bins=bins)
    cap, _ = arimoto_blahut(P)
    return float(max(cap, 0.0))
