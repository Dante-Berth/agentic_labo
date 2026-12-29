"""Pure domain code: the model and the readings as data structures.

Nothing here reads a file, starts a process or consults the environment.
"""

from agentic_labo.domain.layout import (
    EmptyLayoutError,
    Grid,
    Layout,
    PlacementFailedError,
    correlated_field,
    distance_to,
    ellipse,
    hex_points,
    inside,
    largest_component,
    quantile_mask,
    scatter,
    shell,
    stack,
    where_field_exceeds,
)
from agentic_labo.domain.paired import (
    PairedResult,
    Spread,
    UnpairedKeysError,
    align_on_keys,
    paired_difference,
    spread,
)

__all__ = [
    "EmptyLayoutError",
    "Grid",
    "Layout",
    "PairedResult",
    "PlacementFailedError",
    "Spread",
    "UnpairedKeysError",
    "align_on_keys",
    "correlated_field",
    "distance_to",
    "ellipse",
    "hex_points",
    "inside",
    "largest_component",
    "paired_difference",
    "quantile_mask",
    "scatter",
    "shell",
    "spread",
    "stack",
    "where_field_exceeds",
]
