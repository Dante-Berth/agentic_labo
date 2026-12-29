"""Black-box search at a declared budget. Pure: the objective is given, never called from here.

Both searches propose a **batch** and are then told its scores. That shape is not an accident:
one engine call is a minute and a batch of six runs on six pinned cores in the same minute
([`backend/batch.py`](../backend/batch.py)), so a sequential optimiser would be six times slower in
wall time at the same budget and the comparison between methods would be about patience.

The budget is counted in proposals, not in generations. Two methods are comparable only if they
spent the same number of engine calls, so `run_search` stops at the budget exactly, truncating the
last batch if it would overshoot.

The two methods here need no dependency. CMA-ES, Bayesian optimisation and ABC-SMC are the next
step and arrive with their own registration; what matters first is that **something** beats a draw
from the prior.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from agentic_labo.explore.space import Space, SpaceError


class SearchError(ValueError):
    """The search as described cannot run, or was told something it did not ask for."""


@dataclass
class Trace:
    """Everything a search has seen, in the order it saw it. The record a verdict is read from."""

    points: list[np.ndarray] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)

    def add(self, points: np.ndarray, scores: np.ndarray) -> None:
        for point, score in zip(np.atleast_2d(points), np.asarray(scores, float), strict=True):
            self.points.append(np.asarray(point, float))
            self.scores.append(float(score))

    def __len__(self) -> int:
        return len(self.scores)

    @property
    def best_index(self) -> int:
        if not self.scores:
            raise SearchError("nothing has been evaluated yet")
        return int(np.argmin(np.where(np.isnan(self.scores), np.inf, self.scores)))

    @property
    def best_point(self) -> np.ndarray:
        return self.points[self.best_index]

    @property
    def best_score(self) -> float:
        return self.scores[self.best_index]

    @property
    def first_point(self) -> np.ndarray:
        """The first proposal: the draw from the prior that R1 uses as its control."""
        if not self.points:
            raise SearchError("nothing has been proposed yet")
        return self.points[0]

    @property
    def first_score(self) -> float:
        return self.scores[0]

    def as_arrays(self) -> tuple[np.ndarray, np.ndarray]:
        return np.array(self.points, float), np.array(self.scores, float)


class RandomSearch:
    """Independent draws from the prior. The baseline every other method has to beat.

    It is not a straw man: in a few dimensions, at a budget of a few dozen, a random search is
    hard to beat, and a method that does not beat it is not worth its dependency.
    """

    def __init__(self, space: Space, rng: np.random.Generator, *, batch: int = 1) -> None:
        if batch < 1:
            raise SearchError(f"batch={batch}")
        self.space, self.rng, self.batch = space, rng, batch
        self.trace = Trace()

    def ask(self, count: int | None = None) -> np.ndarray:
        return self.space.sample(self.rng, self.batch if count is None else count)

    def tell(self, points: np.ndarray, scores: np.ndarray) -> None:
        self.trace.add(points, scores)


class EvolutionSearch:
    """A (µ, λ) evolution strategy in the unit cube, with one isotropic step size.

    The step shrinks when a generation fails to improve on its parents and grows when it succeeds
    — the 1/5 rule, which is the oldest step adaptation there is and needs no covariance matrix.
    In two dimensions at a budget of a few dozen that is enough; a covariance is what CMA-ES is
    for, and it earns its place only if it beats this.

    The first generation is drawn from the prior, so its first point is the same control a random
    search gives, at the same cost.
    """

    def __init__(
        self,
        space: Space,
        rng: np.random.Generator,
        *,
        batch: int = 6,
        parents: int = 2,
        step: float = 0.3,
        grow: float = 1.5,
        shrink: float = 0.7,
    ) -> None:
        if batch < 2:
            raise SearchError(f"batch={batch}; an evolution strategy needs at least two children")
        if not 1 <= parents < batch:
            raise SearchError(f"parents={parents} out of a batch of {batch}")
        if not 0 < step <= 1:
            raise SearchError(f"step={step}; the step is a fraction of the unit cube")
        self.space, self.rng, self.batch, self.parents = space, rng, batch, parents
        self.step, self.grow, self.shrink = step, grow, shrink
        self.trace = Trace()
        self._centre: np.ndarray | None = None
        self._best = np.inf

    def ask(self, count: int | None = None) -> np.ndarray:
        wanted = self.batch if count is None else count
        if self._centre is None:
            return self.space.sample(self.rng, wanted)
        children = self._centre + self.step * self.rng.normal(size=(wanted, self.space.dimension))
        return self.space.from_unit(self.space.clip_unit(children))

    def tell(self, points: np.ndarray, scores: np.ndarray) -> None:
        self.trace.add(points, scores)
        scores = np.asarray(scores, float)
        usable = np.where(np.isnan(scores), np.inf, scores)
        keep = min(self.parents, len(usable))
        chosen = np.argsort(usable)[:keep]
        unit = self.space.to_unit(np.atleast_2d(points))[chosen]
        improved = float(usable[chosen[0]]) < self._best
        self._centre = unit.mean(axis=0)
        self._best = min(self._best, float(usable[chosen[0]]))
        self.step = float(
            np.clip(self.step * (self.grow if improved else self.shrink), 1e-4, 1.0)
        )


@dataclass(frozen=True)
class SearchResult:
    """What a search spent and what it found. `control` is its very first proposal."""

    best_point: np.ndarray
    best_score: float
    control_point: np.ndarray
    control_score: float
    calls: int
    trace: Trace

    def as_mapping(self, space: Space) -> dict[str, float]:
        return space.as_mappings(self.best_point.reshape(1, -1))[0]


def run_search(
    search: RandomSearch | EvolutionSearch,
    evaluate: Callable[[np.ndarray], np.ndarray],
    *,
    budget: int,
) -> SearchResult:
    """Spend exactly `budget` evaluations and return the best point and the control.

    `evaluate` takes a (n, d) array of points in natural units and returns n scores, lower being
    better. It is the only thing that touches the world, and it is the caller's.
    """
    if budget < 1:
        raise SearchError(f"budget={budget}; a search with no evaluation has no result")
    while len(search.trace) < budget:
        remaining = budget - len(search.trace)
        points = np.atleast_2d(search.ask(min(search.batch, remaining)))
        if len(points) > remaining:
            points = points[:remaining]
        scores = np.asarray(evaluate(points), float).ravel()
        if scores.shape[0] != points.shape[0]:
            raise SearchError(
                f"{points.shape[0]} points were proposed and {scores.shape[0]} scores came back"
            )
        search.tell(points, scores)
    trace = search.trace
    return SearchResult(
        best_point=trace.best_point,
        best_score=trace.best_score,
        control_point=trace.first_point,
        control_score=trace.first_score,
        calls=len(trace),
        trace=trace,
    )


def best_of_methods(results: dict[str, SearchResult]) -> str:
    """The method with the lowest best score. Raises on a tie rather than picking a dictionary."""
    if not results:
        raise SearchError("no method was run")
    ordered = sorted(results.items(), key=lambda item: item[1].best_score)
    if len(ordered) > 1 and ordered[0][1].best_score == ordered[1][1].best_score:
        raise SpaceError(f"{ordered[0][0]} and {ordered[1][0]} tie at {ordered[0][1].best_score}")
    return ordered[0][0]
