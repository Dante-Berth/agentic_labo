"""Impure code: the engine, the filesystem, the gates. The only half that touches the world.

`domain/` and `summaries/` are pure. Everything here starts a process, writes a directory or reads
a configuration file, and is therefore the half that can be wrong about reality rather than about
arithmetic. The gates live here for that reason: a gate is a claim about what a run did, so it can
only be made where the run happened.
"""

from agentic_labo.backend.gates import (
    GateFailure,
    RulesNotLoadedError,
    RulesReport,
    check_rules_loaded,
    read_rules_log,
    rules_added,
    rules_declared,
)
from agentic_labo.backend.run import (
    EngineNotBuiltError,
    RunDirectoryError,
    RunFailedError,
    RunResult,
    prepare_run_directory,
    run_once,
)

__all__ = [
    "EngineNotBuiltError",
    "GateFailure",
    "RulesNotLoadedError",
    "RulesReport",
    "RunDirectoryError",
    "RunFailedError",
    "RunResult",
    "check_rules_loaded",
    "prepare_run_directory",
    "read_rules_log",
    "rules_added",
    "rules_declared",
    "run_once",
]
