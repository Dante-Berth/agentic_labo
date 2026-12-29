"""The only module in this repository that reads the environment.

Why one module: an engine path guessed in two places is an engine path that will differ in two
places, and the symptom is a run that executed a different model than the one under test. So
`os.environ` is read here and nowhere else (`.claude/rules/code_philosophy.md`), and nothing here
ever falls back to a guessed path — an unset variable raises, naming the variable.

What an engine is, here: **PhysiCell**, one checkout, with branches. `upstream` is pristine 1.14.2
and the denominator of every speedup claim; `accelerated` is the same engine with the faster
BioFVM solver; `<model>-model` branches come off `accelerated`. The branch, not the directory, is
what a measurement reports, so `engine()` records the branch and the commit with every run
([docs/INTEGRATION.md](../docs/INTEGRATION.md)).
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

PHYSICELL_ROOT = "PHYSICELL_ROOT"
PHYSIGYM_ROOT = "PHYSIGYM_ROOT"


class EngineNotConfiguredError(RuntimeError):
    """An engine path was needed and the environment does not say where it is.

    Raised instead of guessing. The message names the variable to set, because an agent reading
    it has to be able to act without reading this source.
    """


class EngineRootInvalidError(RuntimeError):
    """The variable is set, but what it points at is not an engine checkout."""


@dataclass(frozen=True)
class Engine:
    """Where the engine is, and which of its branches this is.

    `branch` and `commit` are `None` when the root is not a git checkout. That is reported rather
    than hidden: a number whose branch is unknown cannot be compared against `upstream`, so L1
    cannot be satisfied for it.
    """

    root: Path
    branch: str | None
    commit: str | None
    dirty: bool

    @property
    def project(self) -> Path:
        """The compiled binary. Its absence means "not built", never "not here"."""
        return self.root / "project"

    @property
    def is_built(self) -> bool:
        return self.project.is_file() and os.access(self.project, os.X_OK)

    def describe(self) -> str:
        """One line for a log entry: every number carries this."""
        where = f"{self.branch or '(no branch)'}@{(self.commit or '?')[:8]}"
        return f"{self.root} [{where}{'+dirty' if self.dirty else ''}]"


def _read(variable: str) -> str:
    value = os.environ.get(variable, "").strip()
    if not value:
        raise EngineNotConfiguredError(
            f"{variable} is not set, and this module never guesses an engine path. "
            f"Set it to the PhysiCell checkout, for example: export {variable}=~/Documents/Git/"
            f"{'PhysiCell' if variable == PHYSICELL_ROOT else 'PhysiGym'}"
        )
    return value


def _git(root: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def engine(*, require_git: bool = False) -> Engine:
    """Resolve `PHYSICELL_ROOT` into a checkout, a branch and a commit.

    `require_git=True` refuses a root that is not a git checkout, which is what a speedup
    measurement needs: without a branch name there is no `upstream` to divide by.
    """
    root = Path(_read(PHYSICELL_ROOT)).expanduser()
    if not root.is_dir():
        raise EngineRootInvalidError(f"{PHYSICELL_ROOT}={root} is not a directory")
    if not (root / "core").is_dir():
        raise EngineRootInvalidError(
            f"{PHYSICELL_ROOT}={root} has no core/ directory, so it is not a PhysiCell checkout. "
            "Point it at the repository root, not at a user project or a config folder."
        )

    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    commit = _git(root, "rev-parse", "HEAD")
    if require_git and (branch is None or commit is None):
        raise EngineRootInvalidError(
            f"{PHYSICELL_ROOT}={root} is not a git checkout, so no branch can be recorded. "
            "A speedup needs a branch name: `upstream` is the only valid denominator (LAW L1)."
        )
    if branch == "HEAD":  # detached: the commit is still exact, the name is not
        branch = None
    status = _git(root, "status", "--porcelain")
    return Engine(root=root, branch=branch, commit=commit, dirty=bool(status))


def physigym_root() -> Path:
    """Resolve `PHYSIGYM_ROOT`. Separate from the engine: PhysiGym is a second checkout."""
    root = Path(_read(PHYSIGYM_ROOT)).expanduser()
    if not root.is_dir():
        raise EngineRootInvalidError(f"{PHYSIGYM_ROOT}={root} is not a directory")
    return root


def interpreter() -> Path:
    """The interpreter that has both PhysiCell and PhysiGym importable.

    On the PhD laptop exactly one virtual environment has both, `PhysiCell/.venv`. Importing
    `physigym` from any other interpreter loads a different checkout — silently, because the
    module name resolves, and the symptom is a model that behaves almost right
    ([docs/INTEGRATION.md](../docs/INTEGRATION.md)). So the path is stated, never inherited.
    """
    candidate = Path(_read(PHYSICELL_ROOT)).expanduser() / ".venv" / "bin" / "python"
    if not candidate.is_file():
        raise EngineRootInvalidError(
            f"{candidate} does not exist. The engine's own virtual environment is the only one "
            "known to have both physicell and physigym importable; running a model script with "
            "any other interpreter loads a different checkout without an error."
        )
    return candidate


def missing() -> list[str]:
    """Which variables are unset, for an integration test to skip on with a useful message."""
    both = (PHYSICELL_ROOT, PHYSIGYM_ROOT)
    return [name for name in both if not os.environ.get(name, "").strip()]
