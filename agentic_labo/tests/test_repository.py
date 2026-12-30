"""Invariants of the repository itself.

These are not tests of the code; they are tests of the protocol's own machinery. A broken
relative link in a skill is invisible until an agent follows it mid-task and reads nothing, and
that failure mode is what the registry files exist to prevent. Measured 2026-12-29: 39 links in
five skills pointed one directory too shallow — ``../../LAWS.md`` from
``.claude/skills/<name>/SKILL.md`` resolves to ``.claude/LAWS.md``, which does not exist.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

# ``](target)`` where target is neither a URL nor a bare anchor; the anchor is stripped.
LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)#\s]+)(?:#[^)]*)?\)")


def markdown_files() -> list[Path]:
    return sorted(
        {
            *REPO.glob("*.md"),
            *REPO.glob("docs/*.md"),
            *REPO.glob(".claude/**/*.md"),
        }
    )


def test_the_repository_has_markdown_to_check():
    assert len(markdown_files()) > 10, "the glob found nothing; the test would pass vacuously"


@pytest.mark.parametrize("path", markdown_files(), ids=lambda p: str(p.relative_to(REPO)))
def test_every_relative_link_resolves_to_a_file_that_exists(path: Path):
    missing = [
        target
        for target in LINK.findall(path.read_text(encoding="utf-8"))
        if not (path.parent / target).resolve().exists()
    ]
    assert not missing, (
        f"{path.relative_to(REPO)} links to {missing}, which do not exist. "
        "A link one level too shallow is the usual cause: from .claude/skills/<name>/SKILL.md "
        "the repository root is ../../../, not ../../."
    )


def test_no_markdown_promises_a_directory_git_cannot_track():
    """An empty directory named in the docs is absent from a clone: git stores no such thing.

    Measured 2026-12-29: ``summaries/``, ``explore/``, ``calib/``, ``backend/`` and ``results/``
    existed on the author's laptop as empty untracked directories and in no clone at all.
    ``summaries/`` now holds a module; the other four were removed and are described in
    ``docs/ARCHITECTURE.md`` as planned, not present.
    """
    empty = [
        d.relative_to(REPO)
        for d in (REPO / "agentic_labo").iterdir()
        if d.is_dir() and d.name != "__pycache__" and not any(p.is_file() for p in d.rglob("*"))
    ]
    assert not empty, (
        f"{empty} hold no file, so a clone will not have them. Either add the module that "
        "justifies the directory, or stop naming it in the documentation."
    )


def test_every_study_asks_for_gate_d():
    """A gate the study must remember to request is a gate the study will forget.

    Measured 2026-12-31: `twin.spec_for` built every `RunSpec` without a `model=`, so all **800**
    engine calls of R1, R2 and R3 recorded "gate D not requested" and no result file held a `model`
    key. The capability was written on 2026-12-30 and wired into no study, while README.md, IDEAS.md
    and docs/PROTOCOL.md all stated that a batch records the model for every call. Nothing could
    fail, because nothing compared the claim to the code. This is that comparison.
    """
    scripts = sorted(REPO.glob("experiments/*/run_*.py"))
    assert scripts, "the glob found no study script; the test would pass vacuously"
    silent = [
        path.relative_to(REPO)
        for path in scripts
        if "open_study(" not in path.read_text(encoding="utf-8")
    ]
    assert not silent, (
        f"{silent} spend engine time without calling open_study, so their runs record "
        "'gate D not requested' and their results cannot name the model they measured. "
        "Call open_study once before the first engine call and pass the declaration to every spec."
    )
