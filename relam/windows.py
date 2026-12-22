"""Layer 1: dual-direction ring buffer.

The whole project's trick is reading the same slice of time both ways:
forward (t -> t+1, breakdown physics) and reverse (t -> t-1,
relaminarization physics). This is the minimal container for that.
"""

from __future__ import annotations

import numpy as np


class DualRing:
    """Fixed-capacity ring; view(k) reads chronological, view_rev(k) reads
    time-reversed. Push is O(1)."""

    def __init__(self, capacity: int, width: int = 1):
        self.cap = int(capacity)
        self.width = int(width)
        self.buf = np.zeros((self.cap, self.width))
        self.pos = 0      # next write slot
        self.filled = 0   # samples seen (<= cap)

    def push(self, v) -> None:
        self.buf[self.pos % self.cap] = v
        self.pos += 1
        self.filled = min(self.filled + 1, self.cap)

    def view(self, k: int | None = None) -> np.ndarray:
        """Chronological order, oldest -> newest."""
        k = self.filled if k is None else min(k, self.filled)
        end = self.pos % self.cap
        start = (self.pos - k) % self.cap
        if start < end and k <= self.filled and self.filled == self.cap:
            return self.buf[start:end]
        idx = (start + np.arange(k)) % self.cap
        return self.buf[idx]

    def view_rev(self, k: int | None = None) -> np.ndarray:
        """Time-reversed: newest -> oldest, i.e. the t -> t-1 direction."""
        return self.view(k)[::-1]
