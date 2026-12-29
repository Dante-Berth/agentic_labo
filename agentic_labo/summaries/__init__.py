"""Summaries: what you read off a snapshot, once the simulation has produced one.

Pure numpy and scipy. Nothing here imports PhysiCell, reads a file, or runs anything, so the
whole module is testable on hand-made arrays with no engine installed — see
``docs/ARCHITECTURE.md`` for why that boundary is where it is.
"""

from agentic_labo.summaries.spatial import (
    anisotropy,
    centroid,
    centroid_distance,
    contact_fraction,
    nearest_distances,
    radius_of_gyration,
    summarize,
)

__all__ = [
    "anisotropy",
    "centroid",
    "centroid_distance",
    "contact_fraction",
    "nearest_distances",
    "radius_of_gyration",
    "summarize",
]
