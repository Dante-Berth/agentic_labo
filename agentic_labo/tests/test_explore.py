"""The parameter space and the two searches, on an objective that costs nothing.

The point of testing a search on a quadratic is not that a quadratic resembles a tumor. It is that
the budget, the bounds, the determinism and the control are properties of the search alone, and
they can be settled in milliseconds instead of in engine calls.
"""

from __future__ import annotations

import numpy as np
import pytest

from agentic_labo.explore import (
    EvolutionSearch,
    Parameter,
    RandomSearch,
    SearchError,
    Space,
    SpaceError,
    relative_error,
    run_search,
)

SPACE = Space(
    (
        Parameter(name="rate", low=1e-3, high=4e-3, log=True),
        Parameter(name="adhesion", low=0.1, high=2.0),
    )
)
TRUTH = np.array([2.5e-3, 1.0])


def quadratic(points: np.ndarray) -> np.ndarray:
    """Distance to the truth in the unit cube, so both parameters weigh the same."""
    unit = SPACE.to_unit(np.atleast_2d(points))
    target = SPACE.to_unit(TRUTH.reshape(1, -1))
    return np.sqrt(((unit - target) ** 2).sum(axis=1))


def flat_in_adhesion(points: np.ndarray) -> np.ndarray:
    """An objective that cannot see the second parameter: the unidentifiable case."""
    unit = SPACE.to_unit(np.atleast_2d(points))
    target = SPACE.to_unit(TRUTH.reshape(1, -1))
    return np.abs(unit[:, 0] - target[0, 0])


# --------------------------------------------------------------------------------------------
# The space
# --------------------------------------------------------------------------------------------


def test_a_reversed_bound_is_refused():
    with pytest.raises(SpaceError):
        Parameter(name="rate", low=4e-3, high=1e-3)


def test_a_log_parameter_cannot_reach_zero():
    with pytest.raises(SpaceError) as refused:
        Parameter(name="rate", low=0.0, high=1.0, log=True)
    assert "log prior cannot reach zero" in str(refused.value)


def test_a_space_with_two_parameters_of_one_name_is_refused():
    with pytest.raises(SpaceError):
        Space((Parameter("rate", 1.0, 2.0), Parameter("rate", 1.0, 2.0)))


def test_an_empty_space_is_refused():
    with pytest.raises(SpaceError):
        Space(())


def test_the_wrong_number_of_columns_is_refused():
    with pytest.raises(SpaceError) as refused:
        SPACE.from_unit(np.zeros((3, 5)))
    assert "2 parameters" in str(refused.value)


def test_a_mapping_with_a_missing_name_is_refused():
    with pytest.raises(SpaceError):
        SPACE.as_point({"rate": 2e-3})


def test_the_unit_cube_round_trips():
    drawn = SPACE.sample(np.random.default_rng(0), 50)
    assert np.allclose(SPACE.from_unit(SPACE.to_unit(drawn)), drawn)


def test_every_draw_is_inside_the_prior():
    drawn = SPACE.sample(np.random.default_rng(1), 500)
    assert SPACE.contains(drawn).all()
    assert drawn[:, 0].min() >= 1e-3 and drawn[:, 0].max() <= 4e-3


def test_a_log_prior_puts_half_its_mass_below_the_geometric_middle():
    drawn = SPACE.sample(np.random.default_rng(2), 20000)
    middle = np.sqrt(1e-3 * 4e-3)
    assert abs((drawn[:, 0] < middle).mean() - 0.5) < 0.02
    linear_middle = (1e-3 + 4e-3) / 2
    assert (drawn[:, 0] < linear_middle).mean() > 0.6     # which a uniform prior would not do


def test_a_point_is_named_by_the_space():
    assert SPACE.as_mappings(TRUTH.reshape(1, -1)) == [{"rate": 2.5e-3, "adhesion": 1.0}]
    assert np.allclose(SPACE.as_point({"adhesion": 1.0, "rate": 2.5e-3}), TRUTH)


def test_the_relative_error_is_per_parameter():
    errors = relative_error(np.array([3.0e-3, 0.5]), TRUTH)
    assert errors == pytest.approx([0.2, 0.5])


# --------------------------------------------------------------------------------------------
# The budget, which is what makes two methods comparable
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("budget", [1, 7, 40])
def test_the_budget_is_spent_exactly(budget):
    spent = []

    def counted(points):
        spent.append(len(points))
        return quadratic(points)

    search = EvolutionSearch(SPACE, np.random.default_rng(0), batch=6)
    result = run_search(search, counted, budget=budget)
    assert sum(spent) == budget and result.calls == budget


def test_a_budget_below_one_is_refused():
    with pytest.raises(SearchError):
        run_search(RandomSearch(SPACE, np.random.default_rng(0)), quadratic, budget=0)


def test_a_wrong_number_of_scores_is_refused():
    with pytest.raises(SearchError) as refused:
        run_search(
            RandomSearch(SPACE, np.random.default_rng(0), batch=4),
            lambda points: np.zeros(len(points) + 1),
            budget=8,
        )
    assert "scores came back" in str(refused.value)


def test_the_same_seed_gives_the_same_search():
    first = run_search(RandomSearch(SPACE, np.random.default_rng(3), batch=5), quadratic, budget=20)
    second = run_search(
        RandomSearch(SPACE, np.random.default_rng(3), batch=5), quadratic, budget=20
    )
    assert np.allclose(first.best_point, second.best_point)
    assert first.best_score == second.best_score


def test_two_seeds_give_two_searches():
    first = run_search(RandomSearch(SPACE, np.random.default_rng(3)), quadratic, budget=20)
    second = run_search(RandomSearch(SPACE, np.random.default_rng(4)), quadratic, budget=20)
    assert not np.allclose(first.best_point, second.best_point)


# --------------------------------------------------------------------------------------------
# The control, and whether a search beats it
# --------------------------------------------------------------------------------------------


def test_the_control_is_the_first_proposal_and_costs_nothing_extra():
    search = RandomSearch(SPACE, np.random.default_rng(5), batch=6)
    result = run_search(search, quadratic, budget=18)
    assert np.allclose(result.control_point, result.trace.points[0])
    assert result.calls == 18                       # the control is inside the budget, not beside
    assert result.best_score <= result.control_score


def test_an_evolution_strategy_starts_from_the_prior_too():
    search = EvolutionSearch(SPACE, np.random.default_rng(6), batch=6)
    result = run_search(search, quadratic, budget=18)
    assert SPACE.contains(result.control_point.reshape(1, -1)).all()


def test_both_searches_beat_the_control_over_five_seeds():
    for name, build in (("random", RandomSearch), ("evolution", EvolutionSearch)):
        gains = []
        for seed in range(5):
            search = build(SPACE, np.random.default_rng(seed), batch=6)
            result = run_search(search, quadratic, budget=40)
            gains.append(result.control_score - result.best_score)
        mean, sd = float(np.mean(gains)), float(np.std(gains, ddof=1))
        assert mean > 0 and mean > sd, f"{name}: {mean:.3f} +- {sd:.3f}"


def test_the_evolution_strategy_beats_the_random_search_at_the_same_budget():
    best = {"random": [], "evolution": []}
    for seed in range(5):
        for name, build in (("random", RandomSearch), ("evolution", EvolutionSearch)):
            search = build(SPACE, np.random.default_rng(seed), batch=6)
            best[name].append(run_search(search, quadratic, budget=40).best_score)
    assert np.mean(best["evolution"]) < np.mean(best["random"])


def test_the_step_shrinks_when_a_generation_does_not_improve():
    search = EvolutionSearch(SPACE, np.random.default_rng(7), batch=6, step=0.3)
    run_search(search, quadratic, budget=36)
    assert search.step < 0.3


def test_every_proposal_stays_inside_the_prior():
    search = EvolutionSearch(SPACE, np.random.default_rng(8), batch=6, step=1.0)
    result = run_search(search, quadratic, budget=60)
    points, _ = result.trace.as_arrays()
    assert SPACE.contains(points).all()


# --------------------------------------------------------------------------------------------
# A parameter the objective cannot see
# --------------------------------------------------------------------------------------------


def test_an_unidentifiable_parameter_is_not_recovered_and_the_other_one_is():
    found = []
    for seed in range(5):
        search = EvolutionSearch(SPACE, np.random.default_rng(seed), batch=6)
        found.append(run_search(search, flat_in_adhesion, budget=40).best_point)
    errors = np.array([relative_error(point, TRUTH) for point in found])
    assert errors[:, 0].mean() < 0.1               # the rate, which the objective can see
    assert errors[:, 1].mean() > 0.2               # the adhesion, which it cannot
    assert errors[:, 1].std(ddof=1) > 0.1          # and it lands somewhere different each time


def test_a_failed_evaluation_does_not_become_the_best_point():
    def sometimes_undefined(points):
        scores = quadratic(points)
        scores[0] = np.nan
        return scores

    search = RandomSearch(SPACE, np.random.default_rng(9), batch=6)
    result = run_search(search, sometimes_undefined, budget=18)
    assert np.isfinite(result.best_score)
