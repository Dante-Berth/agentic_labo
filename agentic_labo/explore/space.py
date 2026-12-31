"""The parameter space a search moves in. Pure: it never evaluates anything.

A parameter carries its own bounds and its own name, and the name is what a settings file is
edited by. Two reasons the bounds live here rather than inside the search: a proposal outside them
is a run the engine may refuse — the reference model aborts above a cell count, so the upper bound
of a growth rate is a measured safety limit, not a preference — and a search that is allowed to
leave the prior is no longer comparable to a draw from the prior, which is the control of
[PREREG.md](../../PREREG.md) R1.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np


class SpaceError(ValueError):
    """The space as described cannot be sampled, or a point does not belong to it."""


@dataclass(frozen=True)
class Parameter:
    """One scalar to be recovered, with the bounds of its prior.

    `log` makes the prior uniform in logarithm, which is what a rate wants: a factor 2 is the same
    step anywhere in the range, and a uniform prior on [1e-3, 4e-3] otherwise puts three quarters
    of its mass above 1.75e-3.
    """

    name: str
    low: float
    high: float
    log: bool = False

    def __post_init__(self) -> None:
        if not self.high > self.low:
            raise SpaceError(f"parameter {self.name!r} has low={self.low} and high={self.high}")
        if self.log and self.low <= 0:
            raise SpaceError(
                f"parameter {self.name!r} is sampled in logarithm and its lower bound is "
                f"{self.low}; a log prior cannot reach zero"
            )


@dataclass(frozen=True)
class Space:
    """An ordered set of parameters. The order is the column order of every point array."""

    parameters: tuple[Parameter, ...]

    def __post_init__(self) -> None:
        if not self.parameters:
            raise SpaceError("a space with no parameter has nothing to search")
        names = [parameter.name for parameter in self.parameters]
        if len(set(names)) != len(names):
            raise SpaceError(f"two parameters share one name: {sorted(names)}")

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(parameter.name for parameter in self.parameters)

    @property
    def dimension(self) -> int:
        return len(self.parameters)

    @property
    def low(self) -> np.ndarray:
        return np.array([parameter.low for parameter in self.parameters], float)

    @property
    def high(self) -> np.ndarray:
        return np.array([parameter.high for parameter in self.parameters], float)

    def sample(self, rng: np.random.Generator, count: int) -> np.ndarray:
        """`count` draws from the prior, in natural units, shape (count, dimension)."""
        if count < 1:
            raise SpaceError(f"count={count}")
        drawn = rng.random((count, self.dimension))
        return self.from_unit(drawn)

    def to_unit(self, points: np.ndarray) -> np.ndarray:
        """Natural units to the unit cube, where a search can take isotropic steps."""
        points = np.atleast_2d(np.asarray(points, float))
        out = np.empty_like(points)
        for index, parameter in enumerate(self.parameters):
            if parameter.log:
                out[:, index] = (np.log(points[:, index]) - np.log(parameter.low)) / (
                    np.log(parameter.high) - np.log(parameter.low)
                )
            else:
                out[:, index] = (points[:, index] - parameter.low) / (
                    parameter.high - parameter.low
                )
        return out

    def from_unit(self, points: np.ndarray) -> np.ndarray:
        """The unit cube back to natural units. Points outside the cube are not silently clipped."""
        points = np.atleast_2d(np.asarray(points, float))
        if points.shape[1] != self.dimension:
            raise SpaceError(
                f"this space has {self.dimension} parameters {self.names} and the points have "
                f"{points.shape[1]} columns"
            )
        out = np.empty_like(points)
        for index, parameter in enumerate(self.parameters):
            if parameter.log:
                span = np.log(parameter.high) - np.log(parameter.low)
                out[:, index] = np.exp(np.log(parameter.low) + points[:, index] * span)
            else:
                out[:, index] = parameter.low + points[:, index] * (parameter.high - parameter.low)
        return out

    def centre(self) -> np.ndarray:
        """The middle of the prior, in the prior's own geometry: geometric where `log` is set.

        This is a baseline, not a convenience. "Return the middle" spends no engine call, and on
        R1's truth it scored better than every method of every study on one of the two parameters,
        which is why `study.write_record` stamps it whether or not a registration asked for it.

        It is a method of the space because the alternative was measured and failed: an analysis
        script recomputed the same quantity with `if name == "rate"` standing in for
        `Parameter.log`, so renaming a parameter would have turned a geometric centre into an
        arithmetic one, silently, in the number a verdict was compared against.
        """
        return self.from_unit(np.full((1, self.dimension), 0.5))[0]

    def clip_unit(self, points: np.ndarray) -> np.ndarray:
        """Bring unit-cube points back inside the cube, which is where the prior ends."""
        return np.clip(np.atleast_2d(np.asarray(points, float)), 0.0, 1.0)

    def contains(self, points: np.ndarray) -> np.ndarray:
        """Per point, whether it is inside the prior. Bounds count as inside."""
        points = np.atleast_2d(np.asarray(points, float))
        return np.all((points >= self.low - 1e-12) & (points <= self.high + 1e-12), axis=1)

    def as_mappings(self, points: np.ndarray) -> list[dict[str, float]]:
        """Points as `{name: value}`, which is what a settings file is written from."""
        points = np.atleast_2d(np.asarray(points, float))
        return [dict(zip(self.names, row, strict=True)) for row in points]

    def as_point(self, values: Mapping[str, float] | Sequence[float]) -> np.ndarray:
        """One `{name: value}` or one row back to an array in this space's column order."""
        if isinstance(values, Mapping):
            missing = set(self.names) - set(values)
            extra = set(values) - set(self.names)
            if missing or extra:
                raise SpaceError(f"missing {sorted(missing)}, unexpected {sorted(extra)}")
            return np.array([float(values[name]) for name in self.names], float)
        row = np.asarray(values, float).ravel()
        if row.size != self.dimension:
            raise SpaceError(f"{row.size} values for {self.dimension} parameters {self.names}")
        return row


def relative_error(estimated: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """|θ̂ − θ| / |θ|, per parameter. The reading R1 registers, so it lives next to the space."""
    estimated = np.asarray(estimated, float)
    truth = np.asarray(truth, float)
    if np.any(truth == 0):
        raise SpaceError("a relative error against a truth of zero is not defined")
    return np.abs(estimated - truth) / np.abs(truth)
