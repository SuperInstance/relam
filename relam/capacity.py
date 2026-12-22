"""Layer 2/3: discrete channel capacity via Arimoto-Blahut.

Treats a binned source X (state at point/time A) and binned sink Y (state
at B) as a discrete memoryless channel p(y|x); iterates the input
distribution toward the capacity-achieving one. A memoryless upper bound
on a system that really has memory — stated as such wherever we cite it.
"""

from __future__ import annotations

import numpy as np


def channel_matrix(x, y, bins=8) -> np.ndarray:
    xs = np.asarray(x).ravel()
    ys = np.asarray(y).ravel()
    qsx = np.quantile(xs, np.linspace(0, 1, bins + 1)); qsx[0], qsx[-1] = -np.inf, np.inf
    qsy = np.quantile(ys, np.linspace(0, 1, bins + 1)); qsy[0], qsy[-1] = -np.inf, np.inf
    ex, ey = np.unique(qsx), np.unique(qsy)
    if len(ex) < 3 or len(ey) < 3:
        return np.eye(2)
    xi = np.digitize(xs, ex[1:-1]); yi = np.digitize(ys, ey[1:-1])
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
