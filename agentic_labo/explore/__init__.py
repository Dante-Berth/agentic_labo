"""Search: where to evaluate next, given what has been evaluated. Pure numpy.

Nothing here runs a simulation. A search proposes points and is told their scores; the objective
belongs to the caller, which is what keeps the whole module testable on a quadratic in
milliseconds and what stops a search from quietly reaching the engine.
"""

from agentic_labo.explore.identifiability import ChannelScreen, screen_channels
from agentic_labo.explore.search import (
    EvolutionSearch,
    RandomSearch,
    SearchError,
    SearchResult,
    Trace,
    best_of_methods,
    run_search,
)
from agentic_labo.explore.space import Parameter, Space, SpaceError, relative_error

__all__ = [
    "ChannelScreen",
    "EvolutionSearch",
    "Parameter",
    "RandomSearch",
    "SearchError",
    "SearchResult",
    "Space",
    "SpaceError",
    "Trace",
    "best_of_methods",
    "relative_error",
    "run_search",
    "screen_channels",
]
