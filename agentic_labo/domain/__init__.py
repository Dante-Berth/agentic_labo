"""Pure domain code: the model and the readings as data structures.

Nothing here reads a file, starts a process or consults the environment.
"""

from agentic_labo.domain.paired import (
    PairedResult,
    Spread,
    UnpairedKeysError,
    align_on_keys,
    paired_difference,
    spread,
)

__all__ = [
    "PairedResult",
    "Spread",
    "UnpairedKeysError",
    "align_on_keys",
    "paired_difference",
    "spread",
]
