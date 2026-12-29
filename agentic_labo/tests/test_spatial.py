"""Tests of the spatial summaries.

Every expected value here is a geometric fact computed by hand, never a re-evaluation of the
implementation's own expression: a test that recomputes the code under test asserts nothing.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from agentic_labo.summaries import (
    anisotropy,
    centroid,
    centroid_distance,
    contact_fraction,
    nearest_distances,
    radius_of_gyration,
    summarize,
)


def test_the_contact_fraction_counts_probes_within_the_radius() -> None:
    # One reference cell at the origin; probes at 1, 5 and 20 µm. At a 10 µm radius, two of the
    # three are in contact.
    reference = np.array([[0.0, 0.0]])
    probes = np.array([[1.0, 0.0], [5.0, 0.0], [20.0, 0.0]])
    assert contact_fraction(reference, probes, radius=10.0) == pytest.approx(2.0 / 3.0)


def test_a_probe_exactly_on_the_radius_counts_as_contact() -> None:
    # The boundary is included, so the number is a closed condition: a cell touching the sphere
    # of influence is inside it. Stated here so a later change of inequality fails loudly.
    assert contact_fraction(np.array([[0.0, 0.0]]), np.array([[10.0, 0.0]]), 10.0) == 1.0


def test_the_nearest_reference_is_used_not_the_first_one() -> None:
    # The probe is 50 µm from the first reference cell and 2 µm from the second. A radius of 10
    # must find it in contact, which only the nearest-neighbour query does.
    reference = np.array([[50.0, 0.0], [2.0, 0.0]])
    assert contact_fraction(reference, np.array([[0.0, 0.0]]), 10.0) == 1.0


def test_an_eradicated_reference_population_is_undefined_not_zero() -> None:
    # The deliberate departure from the PhD's ``phi``, which returned 0.0 here. An eradicated
    # tumor is the goal and total immune exclusion is the worst outcome; they must not print the
    # same number. See the module docstring.
    assert math.isnan(contact_fraction(np.empty((0, 2)), np.array([[0.0, 0.0]]), 10.0))
    assert math.isnan(contact_fraction(np.array([[0.0, 0.0]]), np.empty((0, 2)), 10.0))


def test_a_radius_of_zero_is_refused() -> None:
    with pytest.raises(ValueError, match="radius must be positive"):
        contact_fraction(np.array([[0.0, 0.0]]), np.array([[0.0, 0.0]]), 0.0)


def test_the_distances_are_returned_one_per_probe() -> None:
    reference = np.array([[0.0, 0.0]])
    probes = np.array([[3.0, 4.0], [0.0, 1.0]])
    distances = nearest_distances(reference, probes)
    assert distances.shape == (2,)
    assert distances[0] == pytest.approx(5.0)  # the 3-4-5 triangle
    assert distances[1] == pytest.approx(1.0)


def test_the_distances_of_an_empty_population_are_an_empty_array() -> None:
    # Not a zero and not a nan: there is nothing to report, and a caller taking a mean of this
    # gets numpy's own empty-slice warning rather than a silent zero.
    assert nearest_distances(np.empty((0, 2)), np.array([[0.0, 0.0]])).shape == (0,)


def test_the_centroid_is_the_mean_position() -> None:
    assert centroid(np.array([[0.0, 0.0], [4.0, 2.0]])) == pytest.approx((2.0, 1.0))


def test_the_radius_of_gyration_of_a_unit_cross_is_one() -> None:
    # Four cells each exactly 1 µm from their common centroid, so the root mean square distance
    # is 1 by construction, whatever the formula does with the signs.
    cross = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
    assert radius_of_gyration(cross) == pytest.approx(1.0)


def test_the_radius_of_gyration_scales_with_the_population() -> None:
    cross = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
    assert radius_of_gyration(cross * 7.0) == pytest.approx(7.0)


def test_a_single_cell_has_no_extent() -> None:
    assert math.isnan(radius_of_gyration(np.array([[3.0, 3.0]])))


def test_an_isotropic_cloud_has_an_anisotropy_near_one() -> None:
    rng = np.random.default_rng(0)
    angles = rng.uniform(0.0, 2.0 * math.pi, size=4000)
    radii = np.sqrt(rng.uniform(0.0, 1.0, size=4000))  # uniform over the disc
    disc = np.column_stack([radii * np.cos(angles), radii * np.sin(angles)])
    assert anisotropy(disc) == pytest.approx(1.0, abs=0.08)


def test_the_anisotropy_recovers_the_axis_ratio_of_an_ellipse() -> None:
    # For points uniform in an ellipse the covariance eigenvalues are a²/4 and b²/4, so the
    # ratio of the principal spreads is a/b = 4 — a fact about ellipses, not about this code.
    rng = np.random.default_rng(1)
    angles = rng.uniform(0.0, 2.0 * math.pi, size=20000)
    radii = np.sqrt(rng.uniform(0.0, 1.0, size=20000))
    stretched = np.column_stack([40.0 * radii * np.cos(angles), 10.0 * radii * np.sin(angles)])
    assert anisotropy(stretched) == pytest.approx(4.0, rel=0.05)


def test_the_anisotropy_does_not_depend_on_the_orientation() -> None:
    rng = np.random.default_rng(2)
    angles = rng.uniform(0.0, 2.0 * math.pi, size=20000)
    radii = np.sqrt(rng.uniform(0.0, 1.0, size=20000))
    stretched = np.column_stack([40.0 * radii * np.cos(angles), 10.0 * radii * np.sin(angles)])
    turn = math.radians(37.0)
    rotation = np.array(
        [[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]]
    )
    assert anisotropy(stretched @ rotation.T) == pytest.approx(anisotropy(stretched), rel=1e-9)


def test_a_collinear_population_is_reported_as_degenerate_not_clipped() -> None:
    # A perfect line has no second axis. ``inf`` says so; a clipped large number would look like
    # an ordinary measurement and enter a mean.
    line = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0], [3.0, 3.0]])
    assert anisotropy(line) == math.inf


def test_two_cells_have_no_anisotropy() -> None:
    assert math.isnan(anisotropy(np.array([[0.0, 0.0], [1.0, 0.0]])))


def test_the_centroid_distance_is_the_distance_between_the_two_centres() -> None:
    a = np.array([[0.0, 0.0], [0.0, 2.0]])  # centroid (0, 1)
    b = np.array([[3.0, 5.0], [3.0, 3.0]])  # centroid (3, 4)
    assert centroid_distance(a, b) == pytest.approx(math.hypot(3.0, 3.0))


def test_summarize_returns_every_key_for_every_group_even_when_undefined() -> None:
    # The contract that makes a table of these have no holes: an empty group still produces its
    # keys, with nan values. A missing key would break a DataFrame built over several snapshots.
    groups = {
        "tumor": np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]]),
        "cd8": np.empty((0, 2)),
    }
    out = summarize(groups, reference="tumor", contact_radius=15.0)
    assert out["cd8_count"] == 0.0
    for key in ("cd8_contact", "cd8_to_tumor", "cd8_nearest_mean", "cd8_nearest_p10"):
        assert key in out
        assert math.isnan(out[key])


def test_summarize_does_not_measure_the_reference_against_itself() -> None:
    groups = {"tumor": np.array([[0.0, 0.0]]), "cd8": np.array([[1.0, 0.0]])}
    out = summarize(groups, reference="tumor", contact_radius=5.0)
    assert "tumor_contact" not in out
    assert "tumor_to_tumor" not in out
    assert out["cd8_contact"] == 1.0


def test_summarize_reports_the_same_contact_fraction_as_the_single_function() -> None:
    rng = np.random.default_rng(3)
    groups = {"tumor": rng.uniform(-50, 50, (40, 2)), "cd8": rng.uniform(-200, 200, (60, 2))}
    out = summarize(groups, reference="tumor", contact_radius=20.0)
    assert out["cd8_contact"] == contact_fraction(groups["tumor"], groups["cd8"], 20.0)


def test_a_reference_that_is_not_a_group_is_refused() -> None:
    with pytest.raises(KeyError, match="reference 'stroma' is not one of"):
        summarize({"tumor": np.array([[0.0, 0.0]])}, reference="stroma", contact_radius=1.0)


def test_a_three_column_table_is_refused_rather_than_read_as_positions() -> None:
    # A cell table sliced with one column too many (x, y, z, or x, y, type) must not be silently
    # accepted: the extra column would be read as a coordinate.
    with pytest.raises(ValueError, match=r"\(n, 2\) array of positions"):
        centroid(np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]))
