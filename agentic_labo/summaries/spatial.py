"""Spatial summaries of a cell population: what a count throws away.

[L8](../../LAWS.md) says an agent-based model calibrated on counts adds nothing an ODE would not
add more cheaply. These are the quantities that need the positions. Every function takes plain
``(n, 2)`` arrays and returns plain floats, so the module is pure and testable with no simulator.

Extracted from four generators found in the PhD trees (``docs/INVENTORY.md``): ``common.geometry``,
``cold_model/analyse.phi``, ``make_ic_divergence.features`` and ``new_metrics.coverage``. Each was
written for one experiment, with its cell types and radii baked in; here the groups and the radius
are arguments.

**One deliberate change of behaviour.** The PhD's ``phi`` returns ``0.0`` when either population is
empty. That makes tumor eradication — the goal — print the same number as total immune exclusion
— the worst outcome. Here an undefined contact fraction is ``nan``, and the caller must decide
what an empty population means for its objective.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
from scipy.spatial import cKDTree

__all__ = [
    "anisotropy",
    "centroid",
    "centroid_distance",
    "contact_fraction",
    "local_density",
    "nearest_distances",
    "neighbor_spacing",
    "radius_of_gyration",
    "summarize",
]


def contact_fraction(reference_xy: np.ndarray, probe_xy: np.ndarray, radius: float) -> float:
    """Fraction of ``probe`` cells within ``radius`` of their nearest ``reference`` cell.

    The infiltration or contact score: with tumor as the reference and cytotoxic cells as the
    probe, it is the fraction of the immune population that has actually reached the tumor.

    Returns ``nan`` when either population is empty, because the fraction is then undefined —
    an eradicated tumor and an excluded immune population are not the same outcome and must not
    share a number. Check ``counts`` beside this value.
    """
    ref = _points(reference_xy, "reference_xy")
    probe = _points(probe_xy, "probe_xy")
    if radius <= 0:
        raise ValueError(f"radius must be positive, got {radius}")
    if len(ref) == 0 or len(probe) == 0:
        return float("nan")
    distances, _ = cKDTree(ref).query(probe)
    return float(np.mean(distances <= radius))


def nearest_distances(reference_xy: np.ndarray, probe_xy: np.ndarray) -> np.ndarray:
    """Distance from each ``probe`` cell to its nearest ``reference`` cell.

    The distribution, not a summary of it: the mean and a low percentile answer different
    questions, and which one is read belongs in the registration, not in this function.
    """
    ref = _points(reference_xy, "reference_xy")
    probe = _points(probe_xy, "probe_xy")
    if len(ref) == 0 or len(probe) == 0:
        return np.empty(0)
    distances, _ = cKDTree(ref).query(probe)
    return np.asarray(distances, dtype=float)


def neighbor_spacing(xy: np.ndarray) -> np.ndarray:
    """Distance from each cell to its nearest **other** cell of the same population.

    The gap that ``nearest_distances`` cannot measure: given one population, every cell is its
    own nearest neighbour at distance zero, so the self match is excluded here explicitly.

    This is *intensive* — it does not grow with the population — which is the whole reason it
    exists beside ``radius_of_gyration``. A radius of gyration is set mostly by how many cells
    there are; a mechanical parameter that changes how tightly cells sit shows up in the spacing
    and is nearly invisible in the extent.

    Returns an empty array for fewer than two cells, where no cell has a neighbour.
    """
    pts = _points(xy, "xy")
    if len(pts) < 2:
        return np.empty(0)
    distances, _ = cKDTree(pts).query(pts, k=2)
    return np.asarray(distances[:, 1], dtype=float)


def local_density(xy: np.ndarray, radius: float) -> np.ndarray:
    """Number of **other** cells within ``radius`` of each cell, one value per cell.

    How crowded each cell's own neighbourhood is. Like ``neighbor_spacing`` it is intensive, and
    it answers a different question: the spacing reads the single closest contact, the density
    reads the whole disc, so a population can tighten its contacts without crowding, or crowd
    without tightening. Which of the two is read belongs in the registration.

    Returns an empty array for an empty population; a lone cell is reported as 0 neighbours,
    which is a measurement and not an undefined value.
    """
    pts = _points(xy, "xy")
    if radius <= 0:
        raise ValueError(f"radius must be positive, got {radius}")
    if len(pts) == 0:
        return np.empty(0)
    tree = cKDTree(pts)
    counts = np.asarray(tree.query_ball_point(pts, radius, return_length=True), dtype=float)
    return counts - 1.0                              # every cell matches itself


def centroid(xy: np.ndarray) -> tuple[float, float]:
    """Centre of mass. ``(nan, nan)`` for an empty population."""
    pts = _points(xy, "xy")
    if len(pts) == 0:
        return (float("nan"), float("nan"))
    return (float(pts[:, 0].mean()), float(pts[:, 1].mean()))


def radius_of_gyration(xy: np.ndarray) -> float:
    """Root mean square distance to the centroid — how spread out the population is.

    ``nan`` for fewer than two cells: one cell has no extent.
    """
    pts = _points(xy, "xy")
    if len(pts) < 2:
        return float("nan")
    centred = pts - pts.mean(axis=0)
    return float(np.sqrt((centred**2).sum(axis=1).mean()))


def anisotropy(xy: np.ndarray) -> float:
    """Elongation: the ratio of the principal spreads, always at least 1.

    1.0 is circular; a barrier or a ring gives a larger value. ``nan`` for fewer than three
    cells, and ``inf`` for a perfectly collinear population, which is degenerate rather than
    infinitely elongated — report it, do not clip it.
    """
    pts = _points(xy, "xy")
    if len(pts) < 3:
        return float("nan")
    centred = pts - pts.mean(axis=0)
    eigenvalues = np.linalg.eigvalsh(np.cov(centred, rowvar=False))
    small, large = float(min(eigenvalues)), float(max(eigenvalues))
    if small <= 0.0:
        return float("inf")
    return float(np.sqrt(large / small))


def centroid_distance(a_xy: np.ndarray, b_xy: np.ndarray) -> float:
    """Distance between two populations' centroids. ``nan`` if either is empty."""
    ax, ay = centroid(a_xy)
    bx, by = centroid(b_xy)
    return float(np.hypot(ax - bx, ay - by))


def summarize(
    groups: Mapping[str, np.ndarray],
    *,
    reference: str,
    contact_radius: float,
    density_radius: float,
) -> dict[str, float]:
    """The full read set for one snapshot, as a flat dictionary.

    This is deliberately a fixed set rather than a choice made per analysis:
    [the protocol](../../docs/PROTOCOL.md) requires the quantities to be named before the result
    is seen, and a function that returns everything removes the temptation to pick the flattering
    one afterwards. ``reference`` names the population the contact and distance quantities are
    measured against — the tumor, usually.

    Keys are ``<group>_<quantity>`` plus ``<group>_contact`` and ``<group>_to_<reference>`` for
    every group other than the reference. Values may be ``nan``; an absent key never happens, so
    a table built from this has no holes.

    ``contact_radius`` and ``density_radius`` are both required and both explicit. They are two
    different lengths asking two different questions — "has this cell reached the tumor" and
    "how crowded is this cell's neighbourhood" — and defaulting one to the other would hide a
    choice inside a summary whose point is that nothing is chosen after the result is seen.
    """
    if reference not in groups:
        raise KeyError(f"reference {reference!r} is not one of {sorted(groups)}")
    out: dict[str, float] = {}
    ref_xy = groups[reference]
    for name, xy in groups.items():
        pts = _points(xy, name)
        cx, cy = centroid(pts)
        out[f"{name}_count"] = float(len(pts))
        out[f"{name}_centroid_x"] = cx
        out[f"{name}_centroid_y"] = cy
        out[f"{name}_gyration"] = radius_of_gyration(pts)
        out[f"{name}_anisotropy"] = anisotropy(pts)
        spacing = neighbor_spacing(pts)
        out[f"{name}_spacing_median"] = (
            float(np.median(spacing)) if len(spacing) else float("nan")
        )
        density = local_density(pts, density_radius)
        out[f"{name}_density_mean"] = float(density.mean()) if len(density) else float("nan")
        if name == reference:
            continue
        out[f"{name}_contact"] = contact_fraction(ref_xy, pts, contact_radius)
        out[f"{name}_to_{reference}"] = centroid_distance(pts, ref_xy)
        distances = nearest_distances(ref_xy, pts)
        out[f"{name}_nearest_mean"] = float(distances.mean()) if len(distances) else float("nan")
        out[f"{name}_nearest_p10"] = (
            float(np.percentile(distances, 10)) if len(distances) else float("nan")
        )
    return out


def _points(xy: np.ndarray, name: str) -> np.ndarray:
    pts = np.asarray(xy, dtype=float)
    if pts.size == 0:
        return np.empty((0, 2))
    if pts.ndim != 2 or pts.shape[1] != 2:
        raise ValueError(f"{name} must be an (n, 2) array of positions, got shape {pts.shape}")
    return pts
