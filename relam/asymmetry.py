"""Layer 3 output: arrow-of-time asymmetry scores.

The headline diagnostic. TE asymmetry between the forward and reverse
reads of the same window:

    dTE = TE_fwd - TE_rev

Hypothesis H2 (docs/THEORY.md): |dTE| stays flat deep in laminar or
developed-chaos regimes and peaks at the transition boundary, where the
system is actively producing entropy and the time arrow is loudest.
This module only measures; claims live in docs/ and results/.
"""

from __future__ import annotations

import numpy as np

from .transfer import delta_te


def dte(x, y, kind="ordinal", bins=8, k=1, l=1) -> float:
    return delta_te(x, y, kind=kind, bins=bins, k=k, l=l, reverse="both")


def flux_asymmetry(field: np.ndarray, pairs, kind="ordinal", bins=8) -> dict:
    """Spatial information flux over a set of (i, j) point pairs from a
    spatio-temporal field of shape (T, X). Returns downstream-minus-upstream
    TE per pair + the net asymmetry."""
    out = {}
    field = np.asarray(field)
    for (i, j) in pairs:
        xi, xj = field[:, i], field[:, j]
        fwd = delta_te(xi, xj, kind=kind, bins=bins, reverse="y")
        out[(i, j)] = fwd
    return out
