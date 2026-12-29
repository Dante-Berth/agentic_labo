"""The distance between what was observed and what a simulation produced. Pure arithmetic.

Everything here is a decision about what "close" means, and each one is stated rather than buried
in a weight.

**Every channel is scaled by its own measurement noise.** A tumor count of 1400 and a radius of
gyration of 19 µm cannot be added. Divided by the noise of their own measurement they both become
"how many standard deviations away", which is addable and which fixes the relative weight of the
channels without a free parameter to tune. A scale is therefore not a knob: it is the declared noise
of the instrument, and it belongs in the registration.

**A count is compared in logarithm.** Growth is multiplicative, so an error of 200 cells on 400 and
on 4000 is not the same error. Comparing logarithms makes the residual a relative error, which is
also what a lognormal measurement noise produces.

**An undefined summary is infinitely far, not zero.** `summaries/spatial.py` returns `nan` where a
summary has no meaning — a contact fraction with no contacts, a radius with no cells. A `nan` in
the simulation is mapped to an infinite distance, so a search walks away from the parameters that
produce it. A `nan` in the observation is refused instead: the data cannot be undefined, and a
missing biopsy is a shorter series, not a series with a hole.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


class ChannelError(ValueError):
    """A channel as described cannot produce a distance that means anything."""


@dataclass(frozen=True)
class Channel:
    """One observable through time, with the noise of its own measurement.

    `scale` is in the channel's own units, or in logarithm when `log` is set — a 10% lognormal
    noise on a count is `scale=0.1, log=True`.
    """

    name: str
    observed: Sequence[float]
    simulated: Sequence[float]
    scale: float
    log: bool = False

    def __post_init__(self) -> None:
        seen, produced = np.asarray(self.observed, float), np.asarray(self.simulated, float)
        if seen.shape != produced.shape:
            raise ChannelError(
                f"channel {self.name!r} compares {seen.shape} observed values against "
                f"{produced.shape} simulated ones; a missing biopsy is a shorter series on both "
                "sides, never a padded one"
            )
        if seen.size == 0:
            raise ChannelError(f"channel {self.name!r} is empty")
        if not self.scale > 0:
            raise ChannelError(
                f"channel {self.name!r} has scale={self.scale}; the scale is the declared "
                "measurement noise and divides the residual, so it cannot be zero or negative"
            )
        if np.isnan(seen).any():
            raise ChannelError(
                f"channel {self.name!r} has an undefined observed value. The data cannot be "
                "undefined: drop that time from both series instead of passing nan"
            )
        if self.log and (seen <= 0).any():
            raise ChannelError(
                f"channel {self.name!r} is compared in logarithm and holds a non-positive "
                f"observed value ({seen.min()}); an extinct population is not a log scale"
            )

    @property
    def residuals(self) -> np.ndarray:
        """Scaled residuals, in units of the noise. `inf` wherever the simulation gave nan."""
        seen = np.asarray(self.observed, float)
        produced = np.asarray(self.simulated, float)
        if self.log:
            # A simulated zero is a real outcome - extinction - and its logarithm is not. It is
            # mapped to infinity for the same reason as nan: it is as far as this channel can say.
            with np.errstate(divide="ignore", invalid="ignore"):
                produced = np.where(produced > 0, np.log(np.maximum(produced, 1e-300)), np.inf)
            seen = np.log(seen)
        difference = np.abs(produced - seen) / self.scale
        return np.where(np.isnan(difference), np.inf, difference)

    @property
    def distance(self) -> float:
        """Root mean square of the scaled residuals: one number for this channel."""
        residuals = self.residuals
        if not np.isfinite(residuals).all():
            return float("inf")
        return float(np.sqrt(np.mean(residuals**2)))


def discrepancy(*channels: Channel) -> float:
    """One number for the whole observation: the root mean square of the channel distances.

    The mean over channels, not the sum, so adding a channel does not by itself make every
    parameter look worse and make two studies with a different channel count incomparable.
    """
    if not channels:
        raise ChannelError("a discrepancy over no channel is not a distance")
    names = [channel.name for channel in channels]
    if len(set(names)) != len(names):
        raise ChannelError(f"two channels share one name: {sorted(names)}")
    distances = np.array([channel.distance for channel in channels], float)
    if not np.isfinite(distances).all():
        return float("inf")
    return float(np.sqrt(np.mean(distances**2)))
