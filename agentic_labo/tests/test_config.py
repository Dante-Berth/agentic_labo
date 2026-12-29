"""The environment module: it resolves or it raises, and it never guesses a path.

The defect these guard against is not a crash. It is a run that executed against a different
checkout, or a different branch of the same checkout, than the one the number was attributed to.
`engine()` therefore records the branch and the commit, and says so when it cannot.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from agentic_labo.config import (
    PHYSICELL_ROOT,
    PHYSIGYM_ROOT,
    Engine,
    EngineNotConfiguredError,
    EngineRootInvalidError,
    engine,
    interpreter,
    missing,
    physigym_root,
)

GIT = ("git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")


def checkout(path: Path, *, branch: str = "upstream") -> Path:
    """A minimal thing that looks like a PhysiCell checkout: a core/ directory, under git."""
    (path / "core").mkdir(parents=True)
    (path / "core" / "PhysiCell_rules.cpp").write_text("// stand-in\n")
    subprocess.run(["git", "init", "-q", "-b", branch, str(path)], check=True)
    subprocess.run([*GIT, "-C", str(path), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(path), "commit", "-qm", "engine"], check=True)
    return path


def test_an_unset_variable_raises_and_names_itself(monkeypatch):
    monkeypatch.delenv(PHYSICELL_ROOT, raising=False)
    with pytest.raises(EngineNotConfiguredError) as raised:
        engine()
    assert PHYSICELL_ROOT in str(raised.value)
    assert "never guesses" in str(raised.value)


def test_a_variable_holding_only_spaces_counts_as_unset(monkeypatch):
    monkeypatch.setenv(PHYSICELL_ROOT, "   ")
    with pytest.raises(EngineNotConfiguredError):
        engine()


def test_a_path_that_is_not_a_directory_is_refused(monkeypatch, tmp_path):
    target = tmp_path / "PhysiCell"
    target.write_text("not a directory")
    monkeypatch.setenv(PHYSICELL_ROOT, str(target))
    with pytest.raises(EngineRootInvalidError, match="is not a directory"):
        engine()


def test_a_directory_without_core_is_refused_and_says_why(monkeypatch, tmp_path):
    """The usual mistake is pointing the variable at a user project or at config/."""
    (tmp_path / "project_dir").mkdir()
    monkeypatch.setenv(PHYSICELL_ROOT, str(tmp_path / "project_dir"))
    with pytest.raises(EngineRootInvalidError) as raised:
        engine()
    assert "no core/ directory" in str(raised.value)


def test_a_checkout_reports_its_branch_and_commit(monkeypatch, tmp_path):
    root = checkout(tmp_path / "PhysiCell", branch="accelerated")
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    found = engine()
    assert found.root == root
    assert found.branch == "accelerated"
    assert found.commit is not None and len(found.commit) == 40
    assert found.dirty is False


def test_an_uncommitted_change_is_reported_as_dirty(monkeypatch, tmp_path):
    """A dirty engine means the commit does not describe what ran. The flag travels with the run."""
    root = checkout(tmp_path / "PhysiCell")
    (root / "core" / "PhysiCell_rules.cpp").write_text("// edited after the commit\n")
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    found = engine()
    assert found.dirty is True
    assert found.describe().endswith("+dirty]")


def test_a_detached_head_drops_the_branch_name_but_keeps_the_commit(monkeypatch, tmp_path):
    root = checkout(tmp_path / "PhysiCell")
    head = subprocess.run(
        [*GIT, "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    subprocess.run([*GIT, "-C", str(root), "checkout", "-q", head], check=True)
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    found = engine()
    assert found.branch is None
    assert found.commit == head
    assert "(no branch)" in found.describe()


def test_a_checkout_that_is_not_under_git_is_allowed_but_unnamed(monkeypatch, tmp_path):
    root = tmp_path / "PhysiCell"
    (root / "core").mkdir(parents=True)
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    found = engine()
    assert found.branch is None and found.commit is None


def test_require_git_refuses_it_because_a_speedup_needs_a_denominator(monkeypatch, tmp_path):
    root = tmp_path / "PhysiCell"
    (root / "core").mkdir(parents=True)
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    with pytest.raises(EngineRootInvalidError) as raised:
        engine(require_git=True)
    assert "upstream" in str(raised.value)


def test_a_tilde_in_the_variable_is_expanded(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    checkout(tmp_path / "PhysiCell")
    monkeypatch.setenv(PHYSICELL_ROOT, "~/PhysiCell")
    assert engine().root == tmp_path / "PhysiCell"


def test_the_binary_is_absent_not_missing(tmp_path):
    """`is_built` is False before `make`, which is a different statement from a wrong path."""
    found = Engine(root=tmp_path, branch="accelerated", commit="a" * 40, dirty=False)
    assert found.project == tmp_path / "project"
    assert found.is_built is False
    found.project.write_text("#!/bin/sh\n")
    assert found.is_built is False  # written, not executable
    found.project.chmod(0o755)
    assert found.is_built is True


def test_describe_is_one_line_carrying_branch_and_short_commit():
    found = Engine(
        root=Path("/engines/PhysiCell"), branch="accelerated", commit="0" * 40, dirty=False
    )
    assert found.describe() == "/engines/PhysiCell [accelerated@00000000]"


def test_physigym_is_a_second_checkout_with_its_own_variable(monkeypatch, tmp_path):
    monkeypatch.delenv(PHYSIGYM_ROOT, raising=False)
    with pytest.raises(EngineNotConfiguredError, match=PHYSIGYM_ROOT):
        physigym_root()
    (tmp_path / "PhysiGym").mkdir()
    monkeypatch.setenv(PHYSIGYM_ROOT, str(tmp_path / "PhysiGym"))
    assert physigym_root() == tmp_path / "PhysiGym"


def test_the_interpreter_is_stated_never_inherited(monkeypatch, tmp_path):
    """Only the engine's own virtual environment imports both modules; any other loads one of them
    from a different checkout, with no error."""
    root = tmp_path / "PhysiCell"
    (root / "core").mkdir(parents=True)
    monkeypatch.setenv(PHYSICELL_ROOT, str(root))
    with pytest.raises(EngineRootInvalidError) as raised:
        interpreter()
    assert "without an error" in str(raised.value)

    venv = root / ".venv" / "bin"
    venv.mkdir(parents=True)
    (venv / "python").write_text("")
    assert interpreter() == venv / "python"


def test_missing_lists_what_an_integration_test_should_skip_on(monkeypatch, tmp_path):
    monkeypatch.delenv(PHYSICELL_ROOT, raising=False)
    monkeypatch.delenv(PHYSIGYM_ROOT, raising=False)
    assert missing() == [PHYSICELL_ROOT, PHYSIGYM_ROOT]
    monkeypatch.setenv(PHYSICELL_ROOT, str(tmp_path))
    assert missing() == [PHYSIGYM_ROOT]
