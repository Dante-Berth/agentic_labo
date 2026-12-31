"""The channel screen, on maps whose answer is known before the fit.

A screen that reports a magnitude can be wrong in a way a yes/no screen cannot: it can report the
right ordering with the wrong units, and a registration reading "3.1 noise units" would act on a
number that means nothing. So every test here fixes the map analytically and compares the screen's
number against the one the map implies, not merely against its neighbour.
"""

from __future__ import annotations

import numpy as np
import pytest

from agentic_labo.explore import ChannelScreen, screen_channels

# Deliberately not the names of any study. This module takes whatever channels and parameters a
# caller declares, and a test that spoke one study's vocabulary would read as a test of that study.
# The names that belong to a study live with that study, in experiments/<date>_<name>/screen.py.
PARAMETERS = ("narrow", "wide")
LOW = np.array([0.0, 0.0])
HIGH = np.array([1.0, 2.0])                          # so the two priors differ by a factor of 2
NARROW, WIDE = 0, 1


def linear_points(n: int = 40, seed: int = 0) -> np.ndarray:
    generator = np.random.default_rng(seed)
    return np.column_stack(
        [generator.uniform(LOW[index], HIGH[index], n) for index in range(len(PARAMETERS))]
    )


def test_a_channel_that_ignores_a_parameter_reports_zero_information():
    """The live/dead separation is the whole purpose; it must not depend on the point draw."""
    points = linear_points()
    observations = np.column_stack(
        [
            3.0 * points[:, NARROW],                        # sees the narrow one only
            0.0 * points[:, NARROW] + 7.0,                  # sees nothing at all
        ]
    )
    screen = screen_channels(
        points,
        observations,
        channels=("sees_narrow", "constant"),
        parameters=PARAMETERS,
        noise={"sees_narrow": 1.0, "constant": 1.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    # 3 units of change per unit of `narrow`, over a prior width of 1, at a noise of 1.
    assert screen.information[0, 0] == pytest.approx(3.0, abs=1e-6)
    assert screen.information[0, 1] == pytest.approx(0.0, abs=1e-6)
    assert np.allclose(screen.information[1], 0.0, atol=1e-6)
    assert screen.dead_channels() == ("constant",)
    assert screen.dead_channels(threshold=4.0) == ("sees_narrow", "constant")


def test_the_declared_noise_is_what_divides_and_not_the_spread():
    """R2's mistake in one assertion: declaring a channel noisier makes it less informative.

    Dividing by a spread measured on the same points would return the same number for both
    channels here, which is exactly the reading that let a dead channel be registered.
    """
    points = linear_points()
    column = 3.0 * points[:, NARROW]
    screen = screen_channels(
        points,
        np.column_stack([column, column]),
        channels=("declared_tight", "declared_loose"),
        parameters=PARAMETERS,
        noise={"declared_tight": 0.5, "declared_loose": 5.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.information[0, 0] == pytest.approx(6.0, abs=1e-6)
    assert screen.information[1, 0] == pytest.approx(0.6, abs=1e-6)
    assert screen.dead_channels() == ("declared_loose",)


def test_a_prior_width_is_part_of_the_information():
    """Two parameters of equal sensitivity are not equally visible when their priors differ.

    `wide` spans 2 and `narrow` spans 1, so the same slope buys twice the information.
    """
    points = linear_points()
    observations = (points[:, NARROW] + points[:, WIDE])[:, None]
    screen = screen_channels(
        points,
        observations,
        channels=("sum",),
        parameters=PARAMETERS,
        noise={"sum": 1.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.information[0, 0] == pytest.approx(1.0, abs=1e-6)
    assert screen.information[0, 1] == pytest.approx(2.0, abs=1e-6)


def test_one_channel_for_two_parameters_is_a_ridge():
    """A single sum channel cannot separate the two: the alignment is exactly +1.

    This is the case an inverse-based reading cannot report at all -- the information matrix is
    [[1, 1], [1, 1]], which is singular -- and it is the shape R1 was in. The bound must therefore
    stay near the prior's own spread: one channel cannot contract two parameters.
    """
    points = linear_points()
    screen = screen_channels(
        points,
        (points[:, NARROW] + points[:, WIDE])[:, None],
        channels=("sum",),
        parameters=PARAMETERS,
        noise={"sum": 1.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.alignment == pytest.approx(1.0, abs=1e-9)
    for name in PARAMETERS:
        assert screen.contraction[name] < 1.2
        assert screen.bound[name] <= screen.prior_sd[name] * (1 + 1e-9)


def test_two_separating_channels_are_not_aligned():
    points = linear_points()
    screen = screen_channels(
        points,
        np.column_stack([points[:, NARROW], points[:, WIDE]]),
        channels=("narrow_only", "wide_only"),
        parameters=PARAMETERS,
        noise={"narrow_only": 0.1, "wide_only": 0.1},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.alignment == pytest.approx(0.0, abs=1e-9)
    # A channel reading the parameter directly at noise 0.1 contributes a precision of 100, and the
    # prior of width 1 contributes 12: the bound is 1/sqrt(112), not 0.1.
    assert screen.bound["narrow"] == pytest.approx(1.0 / np.sqrt(112.0), rel=1e-9)
    assert screen.bound["wide"] == pytest.approx(1.0 / np.sqrt(103.0), rel=1e-9)
    # A uniform prior's own standard deviation is its width over sqrt(12).
    assert screen.prior_sd["narrow"] == pytest.approx(1.0 / np.sqrt(12), rel=1e-9)
    assert screen.contraction["wide"] == pytest.approx(
        (2.0 / np.sqrt(12)) * np.sqrt(103.0), rel=1e-9
    )


def test_a_parameter_no_channel_sees_is_bounded_by_its_prior_and_has_no_alignment():
    """The reading that must not be 0.0-and-separable: nothing saw `wide` at all."""
    points = linear_points()
    screen = screen_channels(
        points,
        (3.0 * points[:, NARROW])[:, None],
        channels=("sees_narrow",),
        parameters=PARAMETERS,
        noise={"sees_narrow": 1.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.alignment is None
    assert screen.bound["wide"] == pytest.approx(screen.prior_sd["wide"], rel=1e-9)
    assert screen.contraction["wide"] == pytest.approx(1.0, rel=1e-9)
    # A slope of 3 at noise 1 is a precision of 9 against the prior's 12: sqrt(21/12).
    assert screen.contraction["narrow"] == pytest.approx(np.sqrt(21.0 / 12.0), rel=1e-9)


def test_a_log_parameter_is_fitted_in_log():
    """A channel linear in the log of a parameter is nonlinear in it; fitting it raw understates it.

    The map is 2*log(x), so across a prior of one decade the channel moves 2*log(10) = 4.6.
    """
    generator = np.random.default_rng(1)
    narrow = np.exp(generator.uniform(np.log(1e-3), np.log(1e-2), 60))
    wide = generator.uniform(0.0, 2.0, 60)
    points = np.column_stack([narrow, wide])
    observations = (2.0 * np.log(narrow))[:, None]
    screen = screen_channels(
        points,
        observations,
        channels=("log_reader",),
        parameters=PARAMETERS,
        noise={"log_reader": 1.0},
        prior_low=np.array([1e-3, 0.0]),
        prior_high=np.array([1e-2, 2.0]),
        log=(True, False),
    )
    assert screen.information[0, 0] == pytest.approx(2.0 * np.log(10.0), rel=1e-6)
    # The bound is relative in log, reported at the prior's geometric centre. The channel's slope
    # in log is 2 at a noise of 1, a precision of 4; the prior of log-width log(10) adds
    # 12/log(10)^2 to it.
    centre = float(np.sqrt(1e-3 * 1e-2))
    precision = 4.0 + 12.0 / np.log(10.0) ** 2
    assert screen.bound["narrow"] == pytest.approx(centre / np.sqrt(precision), rel=1e-6)
    assert screen.prior_sd["narrow"] == pytest.approx(centre * np.log(10.0) / np.sqrt(12), rel=1e-9)


def test_the_residual_measures_the_map_and_not_the_noise():
    """A map with curvature leaves a residual the declared noise knows nothing about."""
    points = linear_points(n=60, seed=2)
    observations = (points[:, WIDE] ** 2)[:, None]
    screen = screen_channels(
        points,
        observations,
        channels=("curved",),
        parameters=PARAMETERS,
        noise={"curved": 1.0},
        prior_low=LOW,
        prior_high=HIGH,
    )
    assert screen.residual["curved"] > 0.2
    assert screen.noise["curved"] == 1.0


def test_report_names_every_channel_and_parameter():
    points = linear_points()
    screen = screen_channels(
        points,
        np.column_stack([points[:, NARROW], points[:, WIDE]]),
        channels=("narrow_only", "wide_only"),
        parameters=PARAMETERS,
        noise={"narrow_only": 0.1, "wide_only": 0.1},
        prior_low=LOW,
        prior_high=HIGH,
    )
    text = screen.report()
    assert isinstance(screen, ChannelScreen)
    for name in ("narrow_only", "wide_only", "narrow", "wide"):
        assert name in text
    assert "dead at 2 noise units" in text


def test_too_few_points_are_refused():
    """Three points fit two parameters and an intercept exactly, so the residual would be zero by
    construction and the screen would report a perfect map for any observation whatever."""
    with pytest.raises(ValueError, match="cannot fit"):
        screen_channels(
            np.zeros((3, 2)),
            np.zeros((3, 1)),
            channels=("one",),
            parameters=PARAMETERS,
            noise={"one": 1.0},
            prior_low=LOW,
            prior_high=HIGH,
        )


def test_mismatched_shapes_are_refused():
    points = linear_points(n=10)
    with pytest.raises(ValueError, match="observations"):
        screen_channels(
            points,
            np.zeros((9, 1)),
            channels=("one",),
            parameters=PARAMETERS,
            noise={"one": 1.0},
            prior_low=LOW,
            prior_high=HIGH,
        )
    with pytest.raises(ValueError, match="parameters"):
        screen_channels(
            points,
            np.zeros((10, 1)),
            channels=("one",),
            parameters=("narrow", "wide", "extra"),
            noise={"one": 1.0},
            prior_low=LOW,
            prior_high=HIGH,
        )
    with pytest.raises(ValueError, match="channels"):
        screen_channels(
            points,
            np.zeros((10, 2)),
            channels=("one",),
            parameters=PARAMETERS,
            noise={"one": 1.0},
            prior_low=LOW,
            prior_high=HIGH,
        )


def test_an_undeclared_or_zero_noise_is_refused():
    """A channel with no declared noise cannot be screened, and a channel at zero noise would
    report infinite information for any slope at all."""
    points = linear_points(n=10)
    with pytest.raises(ValueError, match="no declared noise"):
        screen_channels(
            points,
            np.zeros((10, 1)),
            channels=("unnamed",),
            parameters=PARAMETERS,
            noise={"other": 1.0},
            prior_low=LOW,
            prior_high=HIGH,
        )
    with pytest.raises(ValueError, match="zero noise"):
        screen_channels(
            points,
            np.zeros((10, 1)),
            channels=("one",),
            parameters=PARAMETERS,
            noise={"one": 0.0},
            prior_low=LOW,
            prior_high=HIGH,
        )
