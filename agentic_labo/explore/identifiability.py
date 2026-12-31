"""What an observation can see, before a search is asked to find it. Pure numpy.

A registration names the channels it will read. Nothing in the protocol asked whether those
channels **can see** the parameters, and the cost of not asking is measured on this repository's
own studies, in both directions:

* R1 registered the count and the radius against a rate and an adhesion. Run on R1's own 399
  points, this screen contracts the rate 6.9-fold and the adhesion **1.0-fold** -- that is, not at
  all -- with a sensitivity alignment of -0.932, a ridge. R1's adhesion result was not a search
  that failed. It was a design in which no search could have succeeded, and the screen says so
  from the record R1 itself wrote.
* R2 then added the spacing channel. The same screen, on R2's 399 points, contracts the adhesion
  2.4-fold and puts the alignment at +0.230, separable. The spacing is the only channel in the
  whole observation that sees the adhesion by more than one noise unit (3.1 to 4.2 against 0.1 to
  1.3 for the count and 0.05 to 0.78 for the radius). R2 was the right move, for a reason nobody
  measured at the time.
* Three of the four radius channels are dead at 2 noise units in both studies, and the fourth
  reaches 2.93 for the rate and 0.78 for the adhesion. R3 then registered a search over the
  weights of the three channel families, one of which is this one. That was computable from R1's
  record for free, before R2 and R3 were registered.

An earlier reading of this module's own docstring had R2 adding a dead channel; it confused the
radius, which is dead, with the spacing, which is the only live one for the adhesion. The number
below is what settled it.

This module is that computation. Given points already evaluated and the observation each one
produced -- an existing study's record is exactly this -- it reports four numbers that a
registration can be held to:

1. **Information per channel per parameter.** The sensitivity of each observable to each parameter,
   divided by that channel's declared noise. A channel is *live* for a parameter when moving the
   parameter across the prior moves the channel by more than its noise; below about 2 it is
   decoration, and deleting it changes nothing an argmin can see.
2. **The parameter alignment.** The cosine between the two parameters' sensitivity directions,
   read off the information matrix itself. Near ±1 is a ridge: the two parameters move the channels
   together, so only their combination is identified. Near 0 means they are separately identified,
   however badly. It is read off the information and not off its inverse because the inverse is
   exactly what does not exist in the case that matters: one channel for two parameters makes the
   information singular, and an implementation that inverts it reports no ridge where the ridge is
   perfect.
3. **The bound per parameter**, against the prior's own spread. This is what a perfect search would
   achieve at this observation and this noise. A method that reaches it has nothing left to gain
   from a better search, and the right next move is a better observation. The prior's own precision
   is added to the information, so the bound is finite even for a parameter nothing sees -- it is
   then the prior's own spread, and the contraction is 1.0, which is the honest reading of a design
   that learned nothing.
4. **The declared noise against the measured reproducibility**, which is the only one of the four
   that needs a repeat rather than a spread. A channel declared far above its own reproducibility is
   down-weighted by its registration; R2 declared the spacing at 0.05 against a measured 0.0144, a
   factor of 3.5. The spacing is still the only live channel for the adhesion at that declaration,
   so the 3.5 is headroom the registration gave away, not a defect -- at its own reproducibility it
   would carry 3.5 times the information reported here.

**What this is not.** It is a local linear reading of a nonlinear map, fitted over whatever points
were evaluated, so it bounds what *that* design can learn and says nothing about a multimodal
surface. It replaces a yes/no screen with a magnitude, which is the point: a deletion test on a flat
channel returns "no change" and teaches nothing, because a channel that barely moves cannot move an
argmin whether or not it carries information.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = ["ChannelScreen", "screen_channels"]


@dataclass(frozen=True)
class ChannelScreen:
    """The four readings, with the names they were computed under."""

    channels: tuple[str, ...]
    parameters: tuple[str, ...]
    information: np.ndarray
    """`(channel, parameter)`: noise units of change over one prior width. Below ~2: decoration."""
    alignment: float | None
    """Cosine between the two parameters' sensitivity directions, for exactly two parameters.

    `None` when there are not exactly two, or when some parameter is seen by no channel at all --
    a direction of zero length has no angle, and reporting 0.0 there would read as "separately
    identified" when the truth is "not identified".
    """
    bound: dict[str, float]
    """Standard deviation each parameter can be recovered to, in the parameter's own units.

    Information plus the prior's own precision, so it never exceeds the prior's spread and never
    diverges. A bound equal to `prior_sd` is a parameter the design cannot see.
    """
    prior_sd: dict[str, float]
    """The prior's own spread, so a bound can be read as a contraction factor."""
    residual: dict[str, float]
    """Each channel's spread around the fitted plane: the forward map's own roughness."""
    noise: dict[str, float]
    """The declared noise each channel was divided by."""

    @property
    def contraction(self) -> dict[str, float]:
        """Prior spread over bound. A factor near 1 means the data said nothing."""
        return {
            name: (self.prior_sd[name] / self.bound[name] if self.bound[name] > 0 else float("inf"))
            for name in self.parameters
        }

    def dead_channels(self, threshold: float = 2.0) -> tuple[str, ...]:
        """Channels that see no parameter by more than `threshold` noise units."""
        return tuple(
            name
            for index, name in enumerate(self.channels)
            if float(np.max(np.abs(self.information[index]))) < threshold
        )

    def report(self) -> str:
        lines = [f"{'channel':<14}" + "".join(f"{name:>12}" for name in self.parameters)]
        for index, name in enumerate(self.channels):
            row = "".join(f"{value:>12.2f}" for value in self.information[index])
            lines.append(f"{name:<14}{row}")
        for name in self.parameters:
            lines.append(
                f"  {name}: bound {self.bound[name]:.4g} against prior sd "
                f"{self.prior_sd[name]:.4g} ({self.contraction[name]:.1f}x contraction)"
            )
        if self.alignment is not None:
            lines.append(
                f"  sensitivity alignment of the two parameters: {self.alignment:+.3f} "
                f"({'a ridge' if abs(self.alignment) > 0.9 else 'separable'})"
            )
        for name in self.channels:
            lines.append(
                f"  {name}: declared noise {self.noise[name]:.4g}, map roughness "
                f"{self.residual[name]:.4g} ({self.residual[name] / self.noise[name]:.0%} of it)"
            )
        dead = self.dead_channels()
        lines.append(
            f"  dead at 2 noise units: {', '.join(dead) if dead else 'none'}"
        )
        return "\n".join(lines)


def screen_channels(
    points: np.ndarray,
    observations: np.ndarray,
    *,
    channels: tuple[str, ...],
    parameters: tuple[str, ...],
    noise: dict[str, float],
    prior_low: np.ndarray,
    prior_high: np.ndarray,
    log: tuple[bool, ...] | None = None,
) -> ChannelScreen:
    """Fit each channel against the parameters over evaluated points, and read what it can see.

    `points` is `(n, parameter)` and `observations` is `(n, channel)` -- one row per evaluated
    point, which is what a study's record already holds. A parameter marked `log` is fitted in log,
    because a prior that is log-uniform is a prior whose width is a ratio.

    The noise is the registration's own declared noise per channel, not a spread measured here:
    dividing by a spread measured on the same points would make every channel look equally
    informative, which is the mistake this screen exists to prevent.
    """
    points = np.atleast_2d(np.asarray(points, float))
    observations = np.atleast_2d(np.asarray(observations, float))
    if points.shape[0] != observations.shape[0]:
        raise ValueError(
            f"{points.shape[0]} points against {observations.shape[0]} observations"
        )
    if points.shape[1] != len(parameters):
        raise ValueError(f"{points.shape[1]} columns for {len(parameters)} parameters")
    if observations.shape[1] != len(channels):
        raise ValueError(f"{observations.shape[1]} columns for {len(channels)} channels")
    missing = [name for name in channels if name not in noise]
    if missing:
        raise ValueError(f"no declared noise for {missing}")
    if points.shape[0] < points.shape[1] + 2:
        raise ValueError(
            f"{points.shape[0]} points cannot fit {points.shape[1]} parameters and an intercept "
            "with anything left over to call a residual"
        )

    flags = tuple(False for _ in parameters) if log is None else tuple(log)
    if len(flags) != len(parameters):
        raise ValueError(f"{len(flags)} log flags for {len(parameters)} parameters")
    # Taking the log column by column, and not with a where() over the whole array: a linear
    # parameter whose prior reaches zero is legitimate, and np.where would still evaluate log(0)
    # on it and warn. A log-flagged bound at zero is refused instead, since it has no log.
    low = np.asarray(prior_low, float).astype(float, copy=True)
    high = np.asarray(prior_high, float).astype(float, copy=True)
    scaled = np.array(points, float, copy=True)
    for index, flagged in enumerate(flags):
        if not flagged:
            continue
        if low[index] <= 0 or high[index] <= 0 or np.any(points[:, index] <= 0):
            raise ValueError(
                f"{parameters[index]!r} is declared log but its prior or its points reach zero"
            )
        low[index] = np.log(low[index])
        high[index] = np.log(high[index])
        scaled[:, index] = np.log(points[:, index])
    width = high - low
    if np.any(width <= 0):
        raise ValueError(f"a prior of zero width is not a prior: {prior_low} to {prior_high}")

    design = np.column_stack([np.ones(scaled.shape[0]), scaled])
    jacobian = np.zeros((len(channels), len(parameters)))
    residual: dict[str, float] = {}
    for index, name in enumerate(channels):
        coefficients, *_ = np.linalg.lstsq(design, observations[:, index], rcond=None)
        jacobian[index] = coefficients[1:]
        fitted = design @ coefficients
        spread = observations[:, index] - fitted
        degrees = max(scaled.shape[0] - design.shape[1], 1)
        residual[name] = float(np.sqrt(spread @ spread / degrees))

    sigma = np.array([noise[name] for name in channels], float)
    if np.any(sigma <= 0):
        raise ValueError(f"a channel declared at zero noise is not a channel: {noise}")

    # Information in noise units, per prior width: how many standard deviations the channel moves
    # when the parameter crosses its whole prior. That is the number a registration can read.
    information = np.abs(jacobian) * width[None, :] / sigma[:, None]

    normalised = jacobian / sigma[:, None]
    fisher = normalised.T @ normalised

    # The prior is part of the design: a registration states it, and a parameter no channel sees is
    # recovered to the prior's own spread, not to infinity. Adding its precision is also what keeps
    # the inverse defined when the information is singular, which one channel for two parameters
    # always makes it.
    prior_spread = width / np.sqrt(12)                 # a uniform prior's own standard deviation
    posterior = fisher + np.diag(1.0 / prior_spread**2)
    covariance = np.linalg.inv(posterior)
    deviations = np.sqrt(np.abs(np.diag(covariance)))

    bound: dict[str, float] = {}
    prior_sd: dict[str, float] = {}
    for index, name in enumerate(parameters):
        # A log-fitted parameter's bound is a relative one; report it in the parameter's own units
        # at the centre of its prior, so it can be compared with a relative error.
        centre = float(np.exp((low[index] + high[index]) / 2)) if flags[index] else 1.0
        bound[name] = float(deviations[index] * centre)
        prior_sd[name] = float(prior_spread[index] * centre)

    alignment = None
    if len(parameters) == 2 and fisher[0, 0] > 0 and fisher[1, 1] > 0:
        alignment = float(fisher[0, 1] / np.sqrt(fisher[0, 0] * fisher[1, 1]))

    return ChannelScreen(
        channels=tuple(channels),
        parameters=tuple(parameters),
        information=information,
        alignment=alignment,
        bound=bound,
        prior_sd=prior_sd,
        residual=residual,
        noise={name: float(noise[name]) for name in channels},
    )
