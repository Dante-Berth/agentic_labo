"""The distance between an observation and a simulation, and what it refuses to compare."""

from __future__ import annotations

import numpy as np
import pytest

from agentic_labo.summaries.discrepancy import Channel, ChannelError, discrepancy

COUNTS = [228.0, 384.0, 607.0, 940.0, 1435.0]
RADII = [17.06, 17.52, 18.02, 18.5, 19.54]


def counts(simulated, scale=0.1):
    return Channel(name="tumor", observed=COUNTS, simulated=simulated, scale=scale, log=True)


# --------------------------------------------------------------------------------------------
# What it refuses
# --------------------------------------------------------------------------------------------


def test_two_series_of_different_length_are_not_compared():
    with pytest.raises(ChannelError) as refused:
        counts(COUNTS[:3])
    assert "shorter series on both sides" in str(refused.value)


def test_an_empty_channel_is_refused():
    with pytest.raises(ChannelError):
        Channel(name="tumor", observed=[], simulated=[], scale=0.1)


def test_a_scale_of_zero_is_refused_because_it_divides():
    with pytest.raises(ChannelError) as refused:
        counts(COUNTS, scale=0.0)
    assert "measurement noise" in str(refused.value)


def test_a_negative_scale_is_refused():
    with pytest.raises(ChannelError):
        counts(COUNTS, scale=-0.1)


def test_an_undefined_observation_is_refused_a_hole_is_not_data():
    with pytest.raises(ChannelError) as refused:
        Channel(
            name="radius",
            observed=[17.0, float("nan")],
            simulated=[17.0, 18.0],
            scale=1.0,
        )
    assert "drop that time from both series" in str(refused.value)


def test_a_non_positive_observed_count_is_refused_in_logarithm():
    with pytest.raises(ChannelError) as refused:
        Channel(name="tumor", observed=[0.0, 10.0], simulated=[1.0, 10.0], scale=0.1, log=True)
    assert "extinct population is not a log scale" in str(refused.value)


def test_a_discrepancy_over_no_channel_is_refused():
    with pytest.raises(ChannelError):
        discrepancy()


def test_two_channels_may_not_share_one_name():
    with pytest.raises(ChannelError) as refused:
        discrepancy(counts(COUNTS), counts(COUNTS))
    assert "share one name" in str(refused.value)


# --------------------------------------------------------------------------------------------
# What it computes
# --------------------------------------------------------------------------------------------


def test_the_truth_is_at_distance_zero():
    assert counts(COUNTS).distance == 0.0
    assert discrepancy(counts(COUNTS)) == 0.0


def test_a_relative_error_is_the_same_at_every_scale_of_the_count():
    small = Channel(name="a", observed=[100.0], simulated=[110.0], scale=0.1, log=True)
    large = Channel(name="b", observed=[1000.0], simulated=[1100.0], scale=0.1, log=True)
    assert small.distance == pytest.approx(large.distance)
    assert small.distance == pytest.approx(np.log(1.1) / 0.1)


def test_a_residual_is_counted_in_units_of_its_own_noise():
    one_sd = Channel(name="radius", observed=[17.0], simulated=[18.0], scale=1.0)
    two_sd = Channel(name="radius", observed=[17.0], simulated=[19.0], scale=1.0)
    assert one_sd.distance == pytest.approx(1.0)
    assert two_sd.distance == pytest.approx(2.0)


def test_the_distance_does_not_care_about_the_sign_of_the_error():
    above = Channel(name="radius", observed=[17.0], simulated=[18.0], scale=1.0)
    below = Channel(name="radius", observed=[17.0], simulated=[16.0], scale=1.0)
    assert above.distance == pytest.approx(below.distance)


def test_a_wider_declared_noise_makes_the_same_error_cheaper():
    tight = Channel(name="radius", observed=RADII, simulated=[r + 1 for r in RADII], scale=0.5)
    loose = Channel(name="radius", observed=RADII, simulated=[r + 1 for r in RADII], scale=2.0)
    assert tight.distance == pytest.approx(4 * loose.distance)


def test_an_undefined_simulated_summary_is_infinitely_far():
    broken = Channel(
        name="radius", observed=[17.0, 18.0], simulated=[17.0, float("nan")], scale=1.0
    )
    assert broken.distance == float("inf")
    assert discrepancy(broken, counts(COUNTS)) == float("inf")


def test_a_simulated_extinction_is_infinitely_far_in_logarithm():
    extinct = Channel(name="tumor", observed=[100.0], simulated=[0.0], scale=0.1, log=True)
    assert extinct.distance == float("inf")


def test_adding_a_channel_that_fits_does_not_make_the_point_look_worse_than_it_is():
    one = discrepancy(counts([c * 1.1 for c in COUNTS]))
    two = discrepancy(
        counts([c * 1.1 for c in COUNTS]),
        Channel(name="radius", observed=RADII, simulated=RADII, scale=1.0),
    )
    assert two < one                       # a mean over channels, not a sum
    assert two == pytest.approx(one / np.sqrt(2))


def test_the_channels_are_combined_as_a_root_mean_square():
    first = Channel(name="a", observed=[17.0], simulated=[18.0], scale=1.0)
    second = Channel(name="b", observed=[17.0], simulated=[20.0], scale=1.0)
    assert discrepancy(first, second) == pytest.approx(np.sqrt((1.0**2 + 3.0**2) / 2))


def test_the_distance_grows_with_the_error():
    rising = [
        discrepancy(counts([c * factor for c in COUNTS])) for factor in (1.0, 1.05, 1.2, 1.5)
    ]
    assert rising == sorted(rising) and rising[0] == 0.0
