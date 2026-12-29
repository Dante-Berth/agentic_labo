"""Tests of the pure initial-condition geometry.

The expected values are geometric facts — the area of an ellipse, the nearest-neighbour distance
of a hexagonal packing — not re-evaluations of the code under test. The failure modes recorded in
``docs/INVENTORY.md`` for the PhD generators (cells dropped silently, an empty layout accepted)
each have a test that names them.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.spatial import cKDTree

from agentic_labo.domain.layout import (
    EmptyLayoutError,
    Grid,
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

DOMAIN = Grid(-200.0, 200.0, -200.0, 200.0, 5.0)


# --- the raster -------------------------------------------------------------------------


def test_the_grid_shape_follows_from_the_domain_and_the_step() -> None:
    assert DOMAIN.shape == (80, 80)  # 400 µm / 5 µm
    assert Grid(0.0, 30.0, 0.0, 10.0, 2.0).shape == (15, 5)


def test_the_cell_centres_are_half_a_step_inside_the_domain() -> None:
    xx, yy = Grid(0.0, 10.0, 0.0, 10.0, 2.0).centers()
    assert xx[0, 0] == pytest.approx(1.0)
    assert yy[0, 0] == pytest.approx(1.0)
    assert xx[-1, -1] == pytest.approx(9.0)


def test_the_first_grid_index_runs_along_x() -> None:
    # The [i, j] convention is load-bearing: a transposed field would place a barrier on the
    # wrong side of an asymmetric domain and nothing downstream would notice.
    xx, yy = Grid(0.0, 20.0, 0.0, 10.0, 5.0).centers()
    assert xx.shape == (4, 2)
    assert xx[1, 0] > xx[0, 0]
    assert yy[0, 1] > yy[0, 0]


def test_a_step_of_zero_is_refused() -> None:
    with pytest.raises(ValueError, match="step must be positive"):
        Grid(0.0, 1.0, 0.0, 1.0, 0.0)


def test_an_inverted_domain_is_refused() -> None:
    with pytest.raises(ValueError, match="empty domain"):
        Grid(10.0, 0.0, 0.0, 1.0, 1.0)


def test_sampling_reads_the_cell_that_contains_the_point() -> None:
    grid = Grid(0.0, 10.0, 0.0, 10.0, 2.0)
    field = np.arange(25.0).reshape(5, 5)
    # (3.1, 7.9) is in cell i=1, j=3, whose value is 1 * 5 + 3 = 8.
    assert grid.sample(field, np.array([[3.1, 7.9]]))[0] == 8.0


def test_sampling_outside_the_domain_is_clipped_to_the_border() -> None:
    grid = Grid(0.0, 10.0, 0.0, 10.0, 2.0)
    field = np.arange(25.0).reshape(5, 5)
    assert grid.sample(field, np.array([[-99.0, -99.0]]))[0] == field[0, 0]
    assert grid.sample(field, np.array([[99.0, 99.0]]))[0] == field[-1, -1]


def test_a_field_of_the_wrong_shape_is_refused() -> None:
    with pytest.raises(ValueError, match="does not match grid shape"):
        DOMAIN.sample(np.zeros((3, 3)), np.array([[0.0, 0.0]]))


# --- masks ------------------------------------------------------------------------------


def test_the_ellipse_mask_has_the_area_of_an_ellipse() -> None:
    mask = ellipse(DOMAIN, 0.0, 0.0, 100.0, 50.0)
    area = mask.sum() * DOMAIN.step**2
    assert area == pytest.approx(math.pi * 100.0 * 50.0, rel=0.01)


def test_the_ellipse_is_centred_where_it_is_asked_to_be() -> None:
    mask = ellipse(DOMAIN, 60.0, -30.0, 20.0, 20.0)
    xx, yy = DOMAIN.centers()
    assert xx[mask].mean() == pytest.approx(60.0, abs=DOMAIN.step)
    assert yy[mask].mean() == pytest.approx(-30.0, abs=DOMAIN.step)


def test_rotating_an_ellipse_by_a_quarter_turn_swaps_its_axes() -> None:
    flat = ellipse(DOMAIN, 0.0, 0.0, 100.0, 25.0)
    tall = ellipse(DOMAIN, 0.0, 0.0, 25.0, 100.0)
    turned = ellipse(DOMAIN, 0.0, 0.0, 100.0, 25.0, angle=math.pi / 2.0)
    assert np.array_equal(turned, tall)
    assert not np.array_equal(turned, flat)


def test_a_negative_semi_axis_is_refused() -> None:
    with pytest.raises(ValueError, match="semi-axes must be positive"):
        ellipse(DOMAIN, 0.0, 0.0, -1.0, 10.0)


def test_the_correlated_field_is_standardized_whatever_the_length() -> None:
    # Standardizing is what makes one threshold mean the same thing at two correlation lengths,
    # which is the whole point of the memory note on blobs coming from the threshold.
    for length in (10.0, 40.0):
        field = correlated_field(DOMAIN, np.random.default_rng(0), length)
        assert field.mean() == pytest.approx(0.0, abs=1e-9)
        assert field.std() == pytest.approx(1.0, rel=1e-9)


def test_the_same_seed_gives_the_same_field() -> None:
    a = correlated_field(DOMAIN, np.random.default_rng(7), 30.0)
    b = correlated_field(DOMAIN, np.random.default_rng(7), 30.0)
    assert np.array_equal(a, b)


def test_a_longer_correlation_length_gives_a_smoother_field() -> None:
    # Measured as the mean absolute difference between neighbouring cells, on the same seed:
    # smoothing is the only thing the length does, so this is the property to pin.
    rough = correlated_field(DOMAIN, np.random.default_rng(1), 10.0)
    smooth = correlated_field(DOMAIN, np.random.default_rng(1), 40.0)
    assert np.abs(np.diff(smooth, axis=0)).mean() < np.abs(np.diff(rough, axis=0)).mean()


def test_a_correlation_length_that_flattens_the_field_is_refused() -> None:
    # The degenerate regime the PhD measured above ~130 µm, here made an error instead of a
    # silently uniform field that a threshold would cut at random.
    with pytest.raises(ValueError):
        correlated_field(Grid(0.0, 20.0, 0.0, 20.0, 5.0), np.random.default_rng(0), 1e6)


def test_the_quantile_mask_keeps_the_requested_area_fraction() -> None:
    field = correlated_field(DOMAIN, np.random.default_rng(2), 25.0)
    mask = quantile_mask(field, 0.3)
    assert mask.mean() == pytest.approx(0.3, abs=0.01)


def test_a_fraction_outside_the_open_unit_interval_is_refused() -> None:
    with pytest.raises(ValueError, match=r"fraction must be in \(0, 1\)"):
        quantile_mask(np.zeros((4, 4)), 1.0)


def test_the_largest_component_drops_the_smaller_blob() -> None:
    mask = np.zeros((40, 40), dtype=bool)
    mask[2:6, 2:6] = True  # 16 cells
    mask[20:30, 20:30] = True  # 100 cells
    kept = largest_component(mask)
    assert kept.sum() == 100
    assert kept[25, 25]
    assert not kept[3, 3]


def test_the_largest_component_of_an_empty_mask_is_empty() -> None:
    assert not largest_component(np.zeros((5, 5), dtype=bool)).any()


def test_the_distance_is_zero_inside_the_shape_and_grows_outside() -> None:
    mask = ellipse(DOMAIN, 0.0, 0.0, 50.0, 50.0)
    d = distance_to(DOMAIN, mask)
    assert d[mask].max() == 0.0
    # The far corner is about sqrt(2) * 200 - 50 µm from a disc of radius 50 at the centre.
    assert d[-1, -1] == pytest.approx(math.hypot(197.5, 197.5) - 50.0, abs=3.0 * DOMAIN.step)


def test_the_distance_to_nothing_is_infinite_everywhere() -> None:
    # So that a shell around a shape that does not exist is empty, instead of being the whole
    # domain — the quiet way an absent barrier becomes a barrier everywhere.
    d = distance_to(DOMAIN, np.zeros(DOMAIN.shape, dtype=bool))
    assert np.isinf(d).all()
    assert len(shell(DOMAIN, d, hex_points(DOMAIN, 20.0), 10.0, 30.0)) == 0


# --- points -------------------------------------------------------------------------------


def test_the_hex_packing_puts_neighbours_exactly_one_spacing_apart() -> None:
    # In a hexagonal packing with row pitch spacing*sqrt(3)/2 and a half-spacing offset, the
    # distance to a neighbour in the next row is sqrt((s/2)² + 3s²/4) = s, same as along a row.
    points = hex_points(DOMAIN, 20.0)
    distances, _ = cKDTree(points).query(points, k=2)
    assert distances[:, 1].min() == pytest.approx(20.0, rel=1e-9)


def test_the_hex_packing_stays_inside_the_domain() -> None:
    points = hex_points(DOMAIN, 20.0)
    assert points[:, 0].min() >= DOMAIN.x_min + 20.0
    assert points[:, 0].max() <= DOMAIN.x_max - 20.0
    assert points[:, 1].min() >= DOMAIN.y_min + 20.0


def test_the_hex_packing_has_about_the_density_of_a_hexagonal_lattice() -> None:
    # Density 2 / (sqrt(3) s²) per unit area, over the domain inset by one spacing on each side.
    points = hex_points(DOMAIN, 20.0)
    usable = (400.0 - 2.0 * 20.0) ** 2
    assert len(points) == pytest.approx(usable * 2.0 / (math.sqrt(3.0) * 400.0), rel=0.1)


def test_a_spacing_larger_than_the_domain_gives_no_points_rather_than_an_error() -> None:
    assert hex_points(Grid(0.0, 10.0, 0.0, 10.0, 1.0), 50.0).shape == (0, 2)


def test_only_the_points_in_the_mask_are_kept() -> None:
    mask = ellipse(DOMAIN, 0.0, 0.0, 60.0, 60.0)
    kept = inside(DOMAIN, mask, hex_points(DOMAIN, 15.0))
    assert len(kept) > 0
    assert np.hypot(kept[:, 0], kept[:, 1]).max() <= 60.0 + DOMAIN.step


def test_a_shell_is_a_band_at_a_distance_from_a_shape() -> None:
    core = ellipse(DOMAIN, 0.0, 0.0, 50.0, 50.0)
    d = distance_to(DOMAIN, core)
    ring = shell(DOMAIN, d, hex_points(DOMAIN, 12.0), 20.0, 40.0)
    radii = np.hypot(ring[:, 0], ring[:, 1])
    assert len(ring) > 20
    # Inside a disc of radius 50, the distance is the radius minus 50, so the band is 70 to 90 µm
    # from the centre, up to one grid cell of raster error.
    assert radii.min() >= 70.0 - 2.0 * DOMAIN.step
    assert radii.max() <= 90.0 + 2.0 * DOMAIN.step


def test_a_shell_with_a_positive_lower_bound_leaves_a_gap() -> None:
    core = ellipse(DOMAIN, 0.0, 0.0, 50.0, 50.0)
    d = distance_to(DOMAIN, core)
    points = hex_points(DOMAIN, 12.0)
    touching = shell(DOMAIN, d, points, 0.0, 40.0)
    detached = shell(DOMAIN, d, points, 20.0, 40.0)
    assert len(detached) < len(touching)
    assert np.hypot(detached[:, 0], detached[:, 1]).min() > 50.0


def test_an_inverted_band_is_refused() -> None:
    with pytest.raises(ValueError, match="empty band"):
        shell(DOMAIN, np.zeros(DOMAIN.shape), np.array([[0.0, 0.0]]), 30.0, 10.0)


def test_a_field_threshold_cuts_the_points_it_is_given() -> None:
    field = correlated_field(DOMAIN, np.random.default_rng(4), 30.0)
    points = hex_points(DOMAIN, 15.0)
    kept = where_field_exceeds(DOMAIN, field, points, 0.0)
    assert 0 < len(kept) < len(points)
    assert (DOMAIN.sample(field, kept) > 0.0).all()


def test_scatter_places_exactly_the_number_asked_for() -> None:
    points = scatter(np.random.default_rng(5), DOMAIN, 300)
    assert points.shape == (300, 2)


def test_scatter_respects_a_minimum_distance_from_a_shape() -> None:
    core = ellipse(DOMAIN, 0.0, 0.0, 60.0, 60.0)
    d = distance_to(DOMAIN, core)
    points = scatter(np.random.default_rng(6), DOMAIN, 200, distance=d, min_distance=30.0)
    assert len(points) == 200
    assert np.hypot(points[:, 0], points[:, 1]).min() >= 60.0 + 30.0 - 2.0 * DOMAIN.step


def test_scatter_raises_rather_than_returning_fewer_points() -> None:
    # The failure mode of ``init_conds.py``: a layout with fewer cells than requested, invisible
    # in the output file. Here the admissible region is empty, so the only options are an error
    # or a lie.
    everywhere = np.ones(DOMAIN.shape, dtype=bool)
    d = distance_to(DOMAIN, everywhere)  # zero everywhere
    with pytest.raises(PlacementFailedError, match="placed 0 of 50 points"):
        scatter(np.random.default_rng(7), DOMAIN, 50, distance=d, min_distance=10.0, max_tries=500)


def test_scatter_reports_how_many_it_managed_to_place() -> None:
    # The message carries the count, because "could not place them" and "placed 199 of 200" ask
    # for different fixes.
    core = ellipse(DOMAIN, 0.0, 0.0, 199.0, 199.0)
    d = distance_to(DOMAIN, core)
    with pytest.raises(PlacementFailedError, match=r"placed \d+ of 400 points in \d+ tries"):
        scatter(np.random.default_rng(8), DOMAIN, 400, distance=d, min_distance=5.0, max_tries=800)


def test_scatter_keeps_its_points_inside_the_inset_border() -> None:
    points = scatter(np.random.default_rng(9), DOMAIN, 500, inset=50.0)
    assert points[:, 0].min() >= -150.0
    assert points[:, 0].max() <= 150.0


def test_an_inset_wider_than_the_domain_is_refused() -> None:
    with pytest.raises(ValueError, match="leaves no room"):
        scatter(np.random.default_rng(10), DOMAIN, 1, inset=500.0)


def test_asking_for_no_points_gives_an_empty_array_of_the_right_shape() -> None:
    assert scatter(np.random.default_rng(11), DOMAIN, 0).shape == (0, 2)


def test_a_minimum_distance_without_a_distance_field_is_refused() -> None:
    # Otherwise the argument is accepted and ignored, and the layout silently has no exclusion.
    with pytest.raises(ValueError, match="min_distance was given without a distance field"):
        scatter(np.random.default_rng(12), DOMAIN, 10, min_distance=20.0)


# --- the layout ---------------------------------------------------------------------------


def test_the_layout_keeps_each_group_retrievable_by_label() -> None:
    tumor = np.array([[0.0, 0.0], [1.0, 1.0]])
    cd8 = np.array([[50.0, 50.0]])
    layout = stack({"tumor": tumor, "cd8": cd8})
    assert layout.counts() == {"tumor": 2, "cd8": 1}
    assert np.array_equal(layout.xy("tumor"), tumor)
    assert np.array_equal(layout.xy("cd8"), cd8)
    assert layout.positions.shape == (3, 2)


def test_the_groups_round_trip_through_the_flat_arrays() -> None:
    # ``groups()`` is what the spatial summaries consume, so stacking and regrouping must be the
    # identity — otherwise a label swap between the two would be invisible.
    original = {"a": np.array([[1.0, 2.0]]), "b": np.array([[3.0, 4.0], [5.0, 6.0]])}
    regrouped = stack(original).groups()
    assert list(regrouped) == ["a", "b"]
    for name, arr in original.items():
        assert np.array_equal(regrouped[name], arr)


def test_an_empty_group_keeps_its_place_without_adding_positions() -> None:
    layout = stack({"tumor": np.array([[0.0, 0.0]]), "cd8": np.empty((0, 2))})
    assert layout.counts() == {"tumor": 1}
    assert layout.positions.shape == (1, 2)


def test_a_layout_with_no_cells_at_all_is_refused() -> None:
    # PhysiCell runs an empty initial condition without complaining and the episode looks like a
    # cure, which is the most expensive silent failure in the list.
    with pytest.raises(EmptyLayoutError, match="every group is empty"):
        stack({"tumor": np.empty((0, 2)), "cd8": np.empty((0, 2))})


def test_an_unknown_label_is_an_error_not_an_empty_array() -> None:
    layout = stack({"tumor": np.array([[0.0, 0.0]])})
    with pytest.raises(KeyError, match="no cells labelled 'cd8'"):
        layout.xy("cd8")


def test_a_recipe_composes_from_the_named_steps() -> None:
    # The point of the module: a model's initial condition is a few calls, not a new function.
    # A tumor blob, a fibroblast ring around it with gaps, and scattered immune cells outside.
    rng = np.random.default_rng(13)
    field = correlated_field(DOMAIN, rng, 30.0)
    core = largest_component(quantile_mask(field, 0.15))
    d = distance_to(DOMAIN, core)
    lattice = hex_points(DOMAIN, 14.0)
    layout = stack(
        {
            "tumor": inside(DOMAIN, core, lattice),
            "fibroblast": where_field_exceeds(
                DOMAIN, field, shell(DOMAIN, d, lattice, 10.0, 25.0), -0.3
            ),
            "cd8": scatter(rng, DOMAIN, 40, distance=d, min_distance=60.0),
        }
    )
    counts = layout.counts()
    assert counts["cd8"] == 40
    assert counts["tumor"] > 0
    assert counts["fibroblast"] > 0
    # The ring is outside the core and the immune cells are outside the ring.
    assert DOMAIN.sample(d, layout.xy("fibroblast")).min() >= 10.0
    assert DOMAIN.sample(d, layout.xy("cd8")).min() >= 60.0
