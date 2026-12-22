"""Coupled map lattice: the cheap second toy.

    u_{i,t+1} = (1-eps) f(u_{i,t}) + eps/2 [f(u_{i-1,t}) + f(u_{i+1,t})]
    f(u) = 4 u (1 - u)   (fully chaotic logistic)

eps is the knob: strong coupling synchronizes the lattice (ordered,
laminar-like), weak coupling gives fully developed spatiotemporal chaos.
Crossover is sharp — good for cheap parameter sweeps before spending
KS compute.
"""

from __future__ import annotations

import numpy as np


def f(u: np.ndarray) -> np.ndarray:
    return 4.0 * u * (1.0 - u)


def run(T: int = 4096, n: int = 128, eps: float = 0.1, seed: int = 0):
    rng = np.random.default_rng(seed)
    u = rng.random(n)
    out = np.empty((T, n))
    for t in range(T):
        fu = f(u)
        u = (1.0 - eps) * fu + 0.5 * eps * (np.roll(fu, 1) + np.roll(fu, -1))
        out[t] = u
    return out
