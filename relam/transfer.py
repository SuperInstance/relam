"""Transfer entropy estimators, forward and reverse.

Two estimators, both discrete:
  - `te_binned`: quantile-binned TE with embedding (k=l=1 default). Fast,
    but carries binning bias; use for parametric sweeps.
  - `te_ordinal`: permutation-pattern (order-3) symbols, then TE on the
    symbol streams. Parameter-free marginals, robust on smooth dynamics.

TE(X->Y) = I(Y_{t+1} ; X_t^k | Y_t^l)

Reverse TE is estimated on the time-reversed series. For a strictly
time-symmetric stationary process the two coincide; their difference
(delta TE) is our empirical arrow-of-time / boundary diagnostic.
Surrogate nulls: circular shifts of X relative to Y (kills directed
coupling, keeps marginals + autocorrelation).
"""

from __future__ import annotations

import numpy as np


# ----------------------------- symbols -------------------------------------

def _as_symbols(x: np.ndarray, kind: str, bins: int) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64).ravel()
    if kind == "binned":
        # fixed-width bins on a robust scale (see entropy._probs: quantile
        # binning erases heavy tails by construction)
        med = np.median(x)
        mad = np.median(np.abs(x - med)) * 1.4826
        half = 5.0 * (mad if mad > 0 else (x.std() or 1.0))
        edges = np.linspace(med - half, med + half, bins + 1)
        x = np.clip(np.digitize(x, edges[1:-1]), 0, bins - 1)
        return x.astype(np.int64)
    if kind == "ordinal":
        return ordinal(x, dim=3, delay=1)
    raise ValueError(kind)


def ordinal(x: np.ndarray, dim: int = 3, delay: int = 1) -> np.ndarray:
    """Bandt-Pompe permutation symbols (order `dim`), as ints 0..dim!-1."""
    x = np.asarray(x, dtype=np.float64).ravel()
    n = len(x) - (dim - 1) * delay
    if n <= 0:
        raise ValueError("series too short for ordinal embedding")
    out = np.empty(n, dtype=np.int64)
    for i in range(n):
        window = x[i : i + dim * delay : delay]
        out[i] = _perm_rank(window)
    return out


def _perm_rank(w: np.ndarray) -> int:
    # lexicographic rank of the permutation that sorts w
    order = np.argsort(w, kind="stable")
    rank = 0
    for i in range(len(w)):
        c = int(np.sum(order[:i] > order[i]))
        rank = rank * (len(w) - i) + c  # factorial number system
    return rank


# ------------------------------ core TE ------------------------------------

def _te_from_symbols(xs: np.ndarray, ys: np.ndarray, k: int = 1, l: int = 1) -> float:
    """TE(X->Y) on already-symbolized series, embedding (k on X, l on Y)."""
    xs = np.asarray(xs, dtype=np.int64).ravel()
    ys = np.asarray(ys, dtype=np.int64).ravel()
    m = max(k, l)
    Xh = np.stack([xs[m - j : len(xs) - j] for j in range(k, 0, -1)], axis=1)
    Yh = np.stack([ys[m - j : len(ys) - j] for j in range(l, 0, -1)], axis=1)
    yn = ys[m:]
    # base sizes
    bx = int(xs.max()) + 1
    by = int(ys.max()) + 1
    # encode joint tuples
    cx = Xh[:, 0] if k == 1 else np.ravel_multi_index(Xh.T, (bx,) * k)
    cy = Yh[:, 0] if l == 1 else np.ravel_multi_index(Yh.T, (by,) * l)
    bxy = max(bx, by)
    # joint index (yn, cy, cx)
    idx = (yn * bxy + cy) * bxy + cx
    counts = np.bincount(idx)
    p_xyc = counts / counts.sum()
    nz = p_xyc > 0
    p_xyc = p_xyc[nz]
    idx_nz = np.nonzero(nz)[0]
    yn_c = idx_nz // (bxy * bxy)
    cy_c = (idx_nz // bxy) % bxy
    cx_c = idx_nz % bxy
    # marginals from the same joint (consistent plug-in)
    p_yc = np.bincount(yn_c * bxy + cy_c, weights=p_xyc)
    p_xc_yc = np.bincount(cy_c * bxy + cx_c, weights=p_xyc)
    p_yc_alone = np.bincount(cy_c, weights=p_xyc)
    te = 0.0
    for i in range(len(p_xyc)):
        joint = p_xyc[i]
        denom = p_xc_yc[cy_c[i] * bxy + cx_c[i]] * p_yc[yn_c[i] * bxy + cy_c[i]]
        if joint > 0 and denom > 0:
            te += joint * np.log(joint * p_yc_alone[cy_c[i]] / denom)
    return float(te)


def te(x, y, kind="ordinal", bins=8, k=1, l=1, reverse=False) -> float:
    xs = _as_symbols(np.asarray(x)[::-1] if reverse else x, kind, bins)
    ys = _as_symbols(np.asarray(y)[::-1] if reverse else y, kind, bins)
    return _te_from_symbols(xs, ys, k=k, l=l)


def delta_te(x, y, kind="ordinal", bins=8, k=1, l=1, reverse="y") -> float:
    """TE_fwd - TE_rev on the same data. `reverse` picks the convention:
    'both' reverse both series; 'y' reverses only the target series."""
    fwd = te(x, y, kind=kind, bins=bins, k=k, l=l)
    if reverse == "y":
        rev = te(x, np.asarray(y)[::-1], kind=kind, bins=bins, k=k, l=l)
    else:
        rev = te(x, y, kind=kind, bins=bins, k=k, l=l, reverse=True)
    return fwd - rev


def surrogate_z(x, y, score, n_surr=20, seed=0, **kw) -> float:
    """z of `score(x, y)` against circular-shift surrogates of x."""
    rng = np.random.default_rng(seed)
    base = score(x, y, **kw)
    null = np.empty(n_surr)
    x = np.asarray(x)
    for i in range(n_surr):
        sh = rng.integers(1, len(x))
        null[i] = score(np.roll(x, sh), y, **kw)
    sd = null.std()
    return 0.0 if sd == 0 else float((base - null.mean()) / sd)
