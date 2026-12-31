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

# Deliberately not any study's space. The searches and the space are general, and a test written
# on one study's bounds reads as a test of that study: a reader cannot then tell which assertions
# hold for every space and which were tuned to those numbers. One parameter is log and one is
# linear because that distinction is the module's, and the truth sits **off both centres** -- 4.0
# against a geometric centre of 10.0 and an arithmetic centre of 5.0 -- because a truth at the
# centre of its own prior flatters any method that draws from the prior, which is exactly the
# defect the paired re-analysis found in R1.
SPACE = Space(
    (
        Parameter(name="logged", low=1.0, high=100.0, log=True),
        Parameter(name="linear", low=0.0, high=10.0),
    )
)
TRUTH = np.array([4.0, 4.0])


def quadratic(points: np.ndarray) -> np.ndarray:
    """Distance to the truth in the unit cube, so both parameters weigh the same."""
    unit = SPACE.to_unit(np.atleast_2d(points))
    target = SPACE.to_unit(TRUTH.reshape(1, -1))
    return np.sqrt(((unit - target) ** 2).sum(axis=1))


def flat_in_the_second(points: np.ndarray) -> np.ndarray:
    """An objective that cannot see the second parameter: the unidentifiable case."""
    unit = SPACE.to_unit(np.atleast_2d(points))
    target = SPACE.to_unit(TRUTH.reshape(1, -1))
    return np.abs(unit[:, 0] - target[0, 0])


# --------------------------------------------------------------------------------------------
# The space
# --------------------------------------------------------------------------------------------


def test_a_reversed_bound_is_refused():
    with pytest.raises(SpaceError):
        Parameter(name="logged", low=4.0, high=1.0)


def test_a_log_parameter_cannot_reach_zero():
    with pytest.raises(SpaceError) as refused:
        Parameter(name="logged", low=0.0, high=1.0, log=True)
    assert "log prior cannot reach zero" in str(refused.value)


def test_a_space_with_two_parameters_of_one_name_is_refused():
    with pytest.raises(SpaceError):
        Space((Parameter("same", 1.0, 2.0), Parameter("same", 1.0, 2.0)))


def test_an_empty_space_is_refused():
    with pytest.raises(SpaceError):
        Space(())


def test_the_wrong_number_of_columns_is_refused():
    with pytest.raises(SpaceError) as refused:
        SPACE.from_unit(np.zeros((3, 5)))
    assert "2 parameters" in str(refused.value)


def test_a_mapping_with_a_missing_name_is_refused():
    with pytest.raises(SpaceError):
        SPACE.as_point({"logged": 2.0})


def test_the_unit_cube_round_trips():
    drawn = SPACE.sample(np.random.default_rng(0), 50)
    assert np.allclose(SPACE.from_unit(SPACE.to_unit(drawn)), drawn)


def test_every_draw_is_inside_the_prior():
    drawn = SPACE.sample(np.random.default_rng(1), 500)
    assert SPACE.contains(drawn).all()
    assert drawn[:, 0].min() >= 1.0 and drawn[:, 0].max() <= 100.0


def test_a_log_prior_puts_half_its_mass_below_the_geometric_middle():
    drawn = SPACE.sample(np.random.default_rng(2), 20000)
    middle = np.sqrt(1.0 * 100.0)
    assert abs((drawn[:, 0] < middle).mean() - 0.5) < 0.02
    linear_middle = (1.0 + 100.0) / 2
    assert (drawn[:, 0] < linear_middle).mean() > 0.6     # which a uniform prior would not do


def test_a_point_is_named_by_the_space():
    assert SPACE.as_mappings(TRUTH.reshape(1, -1)) == [{"logged": 4.0, "linear": 4.0}]
    assert np.allclose(SPACE.as_point({"linear": 4.0, "logged": 4.0}), TRUTH)


def test_the_relative_error_is_per_parameter():
    errors = relative_error(np.array([4.8, 2.0]), TRUTH)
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


def test_neither_search_reliably_beats_the_other_at_this_budget():
    """This test asserted the opposite until 2026-12-31, and it was wrong.

    It read `mean(evolution) < mean(random)` over **five** seeds on one study's space, and it
    passed on those five. Measured over 30 seeds, the paired difference is:

    * on that study's space, with its truth at the prior's centre: random ahead by
      0.0157 +/- 0.0603, 1.42 standard errors, evolution better in **9 of 30**;
    * on this neutral space with the truth off centre: evolution ahead by 0.0183 +/- 0.0564,
      1.78 standard errors, better in 19 of 30;
    * on this neutral space with the truth at its centre: 0.0012 +/- 0.0706, 0.09 standard
      errors, better in 15 of 30.

    No ordering survives the change of space, and none of the three reaches two standard errors.
    So the claim the test used to make was a five-seed coincidence, and the fact that the studies
    in this repository report an evolution arm against a random arm at five replicates is the same
    coincidence waiting to be read as a result. What is actually true at this budget is that both
    searches reach a comparable score, which is what is asserted here.
    """
    best = {"random": [], "evolution": []}
    for seed in range(5):
        for name, build in (("random", RandomSearch), ("evolution", EvolutionSearch)):
            search = build(SPACE, np.random.default_rng(seed), batch=6)
            best[name].append(run_search(search, quadratic, budget=40).best_score)
    for name in best:
        assert np.mean(best[name]) < 0.2               # both find the basin at 40 calls
    separation = abs(np.mean(best["evolution"]) - np.mean(best["random"]))
    spread = np.std(best["random"] + best["evolution"], ddof=1)
    assert separation < spread                         # and neither separates from the other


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
        found.append(run_search(search, flat_in_the_second, budget=40).best_point)
    errors = np.array([relative_error(point, TRUTH) for point in found])
    assert errors[:, 0].mean() < 0.1               # the one the objective can see
    assert errors[:, 1].mean() > 0.2               # the one it cannot
    assert errors[:, 1].std(ddof=1) > 0.1          # and it lands somewhere different each time


def test_a_failed_evaluation_does_not_become_the_best_point():
    def sometimes_undefined(points):
        scores = quadratic(points)
        scores[0] = np.nan
        return scores

    search = RandomSearch(SPACE, np.random.default_rng(9), batch=6)
    result = run_search(search, sometimes_undefined, budget=18)
    assert np.isfinite(result.best_score)
