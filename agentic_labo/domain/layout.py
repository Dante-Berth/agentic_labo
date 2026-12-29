"""Initial conditions for an agent-based model, as pure geometry.

Nothing here writes a file, imports PhysiCell, or knows what a cell type means. A layout is a
set of positions with labels; which labels exist is the caller's business.

This generalizes two generators found in the PhD trees (``docs/INVENTORY.md``):
``exploration/cold_model/gen_layouts.py``, which is pure but hard-codes one model's families,
thicknesses, domain size and three type names inside a single ``make(i)`` function, and
``physigym/envs/init_conds.py``, which is 447 lines with the writer fused to the generator. The
decomposition here is the same geometry split into named steps: a raster, masks on it, candidate
points, and filters from the mask to the points. A model recipe is then a few lines of calls
rather than a new function.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label

__all__ = [
    "EmptyLayoutError",
    "Grid",
    "Layout",
    "PlacementFailedError",
    "correlated_field",
    "distance_to",
    "ellipse",
    "hex_points",
    "inside",
    "largest_component",
    "quantile_mask",
    "scatter",
    "shell",
    "stack",
    "where_field_exceeds",
]


class PlacementFailedError(RuntimeError):
    """Rejection sampling could not place the requested number of points."""


class EmptyLayoutError(ValueError):
    """A layout was built with no positions at all."""


@dataclass(frozen=True)
class Grid:
    """A raster over the domain, in the domain's own length unit (µm, for PhysiCell).

    Cell centres sit at ``x_min + (i + 0.5) * step``, which is what makes
    :meth:`sample` a plain integer division. ``step`` is the geometry resolution of the
    *layout*, not the diffusion voxel of the simulation: it only has to resolve the shapes.
    """

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    step: float

    def __post_init__(self) -> None:
        if self.step <= 0:
            raise ValueError(f"step must be positive, got {self.step}")
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError(
                f"empty domain: x [{self.x_min}, {self.x_max}], y [{self.y_min}, {self.y_max}]"
            )

    @property
    def shape(self) -> tuple[int, int]:
        nx = int(round((self.x_max - self.x_min) / self.step))
        ny = int(round((self.y_max - self.y_min) / self.step))
        return max(nx, 1), max(ny, 1)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return self.x_min, self.x_max, self.y_min, self.y_max

    def centers(self) -> tuple[np.ndarray, np.ndarray]:
        """``(XX, YY)`` of cell centres, indexed ``[i, j]`` — ``i`` along x, ``j`` along y."""
        nx, ny = self.shape
        xs = self.x_min + (np.arange(nx) + 0.5) * self.step
        ys = self.y_min + (np.arange(ny) + 0.5) * self.step
        return np.meshgrid(xs, ys, indexing="ij")

    def sample(self, field: np.ndarray, points: np.ndarray) -> np.ndarray:
        """Value of ``field`` at the grid cell containing each point (nearest, clipped)."""
        nx, ny = self.shape
        if field.shape != (nx, ny):
            raise ValueError(f"field shape {field.shape} does not match grid shape {(nx, ny)}")
        pts = _as_points(points)
        if len(pts) == 0:
            return np.empty(0, dtype=field.dtype)
        i = np.clip(((pts[:, 0] - self.x_min) / self.step).astype(int), 0, nx - 1)
        j = np.clip(((pts[:, 1] - self.y_min) / self.step).astype(int), 0, ny - 1)
        return field[i, j]


# --- masks on the grid ------------------------------------------------------------------


def ellipse(
    grid: Grid, cx: float, cy: float, a: float, b: float, angle: float = 0.0
) -> np.ndarray:
    """Boolean mask of the ellipse with semi-axes ``a``, ``b`` rotated by ``angle`` (radians)."""
    if a <= 0 or b <= 0:
        raise ValueError(f"semi-axes must be positive, got a={a}, b={b}")
    xx, yy = grid.centers()
    c, s = math.cos(angle), math.sin(angle)
    u = (xx - cx) * c + (yy - cy) * s
    v = -(xx - cx) * s + (yy - cy) * c
    return (u / a) ** 2 + (v / b) ** 2 <= 1.0


def correlated_field(
    grid: Grid, rng: np.random.Generator, correlation_length: float
) -> np.ndarray:
    """Standardized Gaussian field with the given correlation length, in the grid's unit.

    White noise smoothed by a Gaussian of ``sigma = correlation_length / step / sqrt(2)``, then
    centred and scaled to unit variance so that a threshold is comparable across lengths. The PhD
    measured that the *threshold*, not the correlation length, controls whether the result is one
    compact blob (memory note ``correlation-length-saturates-no-blobs``): lengths above roughly
    130 µm are numerically degenerate, so a large value here buys nothing.
    """
    if correlation_length <= 0:
        raise ValueError(f"correlation_length must be positive, got {correlation_length}")
    nx, ny = grid.shape
    sigma = correlation_length / grid.step / math.sqrt(2.0)
    if sigma >= min(nx, ny) / 2.0:
        # The kernel then spans the whole domain and the smoothed field is constant to within
        # float error. Standardizing would scale that error back up to unit variance, so a
        # threshold on the result would cut rounding noise while looking like a structured field.
        usable = min(nx, ny) / 2.0 * grid.step * math.sqrt(2.0)
        raise ValueError(
            f"correlation_length={correlation_length} needs sigma={sigma:.1f} cells on a "
            f"{nx}x{ny} grid, which averages the whole domain; stay below {usable:.0f} "
            "in the grid's unit, or use a coarser step"
        )
    raw = gaussian_filter(rng.standard_normal((nx, ny)), sigma=sigma, mode="reflect")
    sd = float(raw.std())
    if sd == 0.0:
        raise ValueError("the smoothed field is constant; correlation_length is too large")
    return (raw - raw.mean()) / sd


def quantile_mask(field: np.ndarray, fraction: float) -> np.ndarray:
    """Mask of the highest ``fraction`` of ``field`` by area (``0 < fraction < 1``)."""
    if not 0.0 < fraction < 1.0:
        raise ValueError(f"fraction must be in (0, 1), got {fraction}")
    return field >= np.quantile(field, 1.0 - fraction)


def largest_component(mask: np.ndarray) -> np.ndarray:
    """The single largest 4-connected component of ``mask``; an all-false mask is returned as is."""
    labelled, n = label(mask)
    if n <= 1:
        return mask
    sizes = np.bincount(labelled.ravel())[1:]
    return labelled == 1 + int(np.argmax(sizes))


def distance_to(grid: Grid, mask: np.ndarray) -> np.ndarray:
    """Euclidean distance from each grid cell to the nearest cell of ``mask``, in the grid's unit.

    Zero inside the mask. An all-false mask gives ``inf`` everywhere, which is the honest answer
    and makes a downstream :func:`shell` empty rather than wrong.
    """
    if not mask.any():
        return np.full(mask.shape, np.inf)
    return distance_transform_edt(~mask) * grid.step


# --- candidate points and the filters from a mask to those points ------------------------


def hex_points(grid: Grid, spacing: float) -> np.ndarray:
    """A hexagonal packing of the whole domain at ``spacing`` between neighbours.

    Rows are offset by half a spacing and pitched at ``spacing * sqrt(3) / 2``, which is the
    packing PhysiCell's own cell layouts use. The border is inset by one spacing so that no cell
    is placed against a wall.
    """
    if spacing <= 0:
        raise ValueError(f"spacing must be positive, got {spacing}")
    pitch = spacing * math.sqrt(3.0) / 2.0
    out: list[tuple[float, float]] = []
    y = grid.y_min + spacing
    row = 0
    while y < grid.y_max - spacing:
        x = grid.x_min + spacing + (spacing / 2.0 if row % 2 else 0.0)
        while x < grid.x_max - spacing:
            out.append((x, y))
            x += spacing
        y += pitch
        row += 1
    return np.asarray(out, dtype=float).reshape(-1, 2)


def inside(grid: Grid, mask: np.ndarray, points: np.ndarray) -> np.ndarray:
    """The points falling in ``mask``."""
    pts = _as_points(points)
    if len(pts) == 0:
        return pts
    return pts[grid.sample(mask, pts)]


def shell(
    grid: Grid, distance: np.ndarray, points: np.ndarray, lo: float, hi: float
) -> np.ndarray:
    """The points whose distance lies in ``[lo, hi]`` — a band around a shape.

    This is how a barrier, a capsule or a margin is placed: build ``distance`` with
    :func:`distance_to` on the shape, then take a band outside it. ``lo > 0`` leaves a gap.
    """
    if hi < lo:
        raise ValueError(f"empty band: lo={lo} > hi={hi}")
    pts = _as_points(points)
    if len(pts) == 0:
        return pts
    d = grid.sample(distance, pts)
    return pts[(d >= lo) & (d <= hi)]


def where_field_exceeds(
    grid: Grid, field: np.ndarray, points: np.ndarray, threshold: float
) -> np.ndarray:
    """The points where ``field`` is above ``threshold`` — how a band is given gaps."""
    pts = _as_points(points)
    if len(pts) == 0:
        return pts
    return pts[grid.sample(field, pts) > threshold]


def scatter(
    rng: np.random.Generator,
    grid: Grid,
    n: int,
    *,
    distance: np.ndarray | None = None,
    min_distance: float = 0.0,
    inset: float = 0.0,
    max_tries: int | None = None,
) -> np.ndarray:
    """``n`` uniform points, optionally at least ``min_distance`` away from a shape.

    ``distance`` is a field from :func:`distance_to`. Rejection sampling, so it raises
    :class:`PlacementFailedError` rather than returning fewer points than asked: a layout with
    silently fewer cells than requested is the failure mode ``init_conds.py`` has
    (memory note ``weighted-pick-drops-cells-silently``), and it is invisible in the output file.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n == 0:
        return np.empty((0, 2))
    if distance is None and min_distance > 0.0:
        raise ValueError("min_distance was given without a distance field")
    if distance is not None and min_distance <= 0.0:
        raise ValueError(
            f"a distance field was given with min_distance={min_distance}, which excludes nothing; "
            "pass a positive min_distance or drop the field"
        )
    budget = max_tries if max_tries is not None else max(100 * n, 10_000)
    out = np.empty((n, 2))
    placed = 0
    tries = 0
    lo = np.array([grid.x_min + inset, grid.y_min + inset])
    hi = np.array([grid.x_max - inset, grid.y_max - inset])
    if np.any(hi <= lo):
        raise ValueError(f"inset {inset} leaves no room in the domain {grid.bounds}")
    while placed < n:
        if tries >= budget:
            raise PlacementFailedError(
                f"placed {placed} of {n} points in {tries} tries "
                f"(min_distance={min_distance}, inset={inset}); the admissible region is too small"
            )
        chunk = min(max(n - placed, 1) * 4, 4096)
        cand = rng.uniform(lo, hi, size=(chunk, 2))
        tries += chunk
        if distance is not None and min_distance > 0.0:
            cand = cand[grid.sample(distance, cand) >= min_distance]
        take = min(len(cand), n - placed)
        out[placed : placed + take] = cand[:take]
        placed += take
    return out


# --- the layout itself -------------------------------------------------------------------


class Layout(NamedTuple):
    """Positions with one label each, in a fixed order.

    ``positions`` is ``(n, 2)`` and ``labels`` has length ``n``. The pair is kept rather than a
    DataFrame so that this module needs no pandas and stays importable with numpy and scipy alone.
    """

    positions: np.ndarray
    labels: tuple[str, ...]

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for name in self.labels:
            out[name] = out.get(name, 0) + 1
        return out

    def xy(self, label: str) -> np.ndarray:
        if label not in set(self.labels):
            raise KeyError(f"no cells labelled {label!r}; present: {sorted(set(self.labels))}")
        keep = np.fromiter(
            (name == label for name in self.labels), dtype=bool, count=len(self.labels)
        )
        return self.positions[keep]

    def groups(self) -> dict[str, np.ndarray]:
        """``{label: (n, 2)}`` — the form the spatial summaries take."""
        return {name: self.xy(name) for name in dict.fromkeys(self.labels)}


def stack(groups: Mapping[str, np.ndarray] | Sequence[tuple[str, np.ndarray]]) -> Layout:
    """Build a :class:`Layout` from ``{label: positions}``, keeping the given order.

    Raises :class:`EmptyLayoutError` if every group is empty: an empty initial condition runs
    without error in PhysiCell and produces an episode that looks like a cure.
    """
    items = list(groups.items()) if isinstance(groups, Mapping) else list(groups)
    chunks: list[np.ndarray] = []
    labels: list[str] = []
    for name, arr in items:
        pts = _as_points(arr)
        chunks.append(pts)
        labels.extend([name] * len(pts))
    if not labels:
        raise EmptyLayoutError(
            f"every group is empty: {[name for name, _ in items]}; "
            "PhysiCell would run this without complaining"
        )
    return Layout(np.vstack([c for c in chunks if len(c)]), tuple(labels))


def _as_points(arr: np.ndarray) -> np.ndarray:
    pts = np.asarray(arr, dtype=float)
    if pts.size == 0:
        return np.empty((0, 2))
    if pts.ndim != 2 or pts.shape[1] != 2:
        raise ValueError(f"expected an (n, 2) array of positions, got shape {pts.shape}")
    return pts
