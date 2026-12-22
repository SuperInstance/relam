"""relam — the laminar-turbulent boundary as an information channel.

Reverse-direction (relaminarization-first) instruments for the
laminar-to-turbulent transition: bidirectional transfer entropy,
Renyi/Tsallis intermittency, discrete channel capacity, and the
hysteresis gap between the forward threshold and the reverse threshold.
"""

from .entropy import shannon, renyi, tsallis, increments
from .windows import DualRing
from .transfer import te, delta_te, ordinal, surrogate_z
from .asymmetry import dte, flux_asymmetry
from .capacity import capacity_bits, channel_matrix, arimoto_blahut

__version__ = "0.1.0"
__all__ = [
    "shannon", "renyi", "tsallis", "increments",
    "DualRing",
    "te", "delta_te", "ordinal", "surrogate_z",
    "dte", "flux_asymmetry",
    "capacity_bits", "channel_matrix", "arimoto_blahut",
]
