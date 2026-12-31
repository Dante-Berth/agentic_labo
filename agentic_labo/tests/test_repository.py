"""Invariants of the repository itself.

These are not tests of the code; they are tests of the protocol's own machinery. A broken
relative link in a skill is invisible until an agent follows it mid-task and reads nothing, and
that failure mode is what the registry files exist to prevent. Measured 2026-12-29: 39 links in
five skills pointed one directory too shallow — ``../../LAWS.md`` from
``.claude/skills/<name>/SKILL.md`` resolves to ``.claude/LAWS.md``, which does not exist.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from agentic_labo.study import REGISTRATION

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

    Widened 2026-12-31: the glob was ``run_*.py``, which left the two scripts that spend engine
    time without that prefix outside the only test of the gate, and the check was the string
    ``open_study(`` alone, which a script satisfies while still building every ``RunSpec`` with
    ``model=None`` — the original failure, exactly. Both markers are now required, on every script
    that calls ``run_batch``.
    """
    scripts = [
        path
        for path in sorted(REPO.glob("experiments/*/*.py"))
        if "run_batch(" in path.read_text(encoding="utf-8")
    ]
    assert scripts, "the glob found no study script; the test would pass vacuously"
    silent = [
        path.relative_to(REPO)
        for path in scripts
        for marker in ("open_study(", "model=")
        if marker not in path.read_text(encoding="utf-8")
    ]
    assert not silent, (
        f"{silent} spend engine time without calling open_study, or without passing the "
        "declaration to a spec, so their runs record 'gate D not requested' and their results "
        "cannot name the model they measured. Prefer agentic_labo.study.evaluate, where the "
        "declaration comes from the Study and cannot be left out."
    )


def tracked_files(pattern: str) -> list[Path]:
    """Files git actually tracks. A glob also sees what was never committed, which is the point."""
    listed = subprocess.run(
        ["git", "ls-files", "--", pattern],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode != 0:
        pytest.skip("not a git checkout, so trackedness cannot be read")
    return [REPO / line for line in listed.stdout.splitlines() if line]


def registrations() -> dict[str, str]:
    """``{"R1": "closed 2026-12-30, partial", ...}`` read from PREREG.md's own section headings."""
    found = {}
    for line in (REPO / "PREREG.md").read_text(encoding="utf-8").splitlines():
        match = REGISTRATION.match(line)
        if match:
            found[match.group(1)] = match.group(4).replace("**", "").strip()
    return found


def test_prereg_declares_registrations_this_test_can_read():
    assert len(registrations()) >= 2, (
        "no `## R<n> — <title> (registered <date>, status: …)` heading parsed; either the format "
        "changed or the two tests below would pass vacuously."
    )


def test_every_closed_registration_has_a_tracked_result_file():
    """A conclusion whose numbers are not committed is a conclusion nobody can re-derive.

    Measured 2026-12-31: `shape_probe.py` made `--out` optional, defaulting to None. It ran 53
    engine calls, closed a research direction in CLOSED.md, and wrote no record at all — its
    24-channel table survives only as prose retyped into RESEARCH_LOG.md. Meanwhile the re-analysis
    script states that re-running it *is* the check, because every number it prints is a function
    of a committed file. That property is what this test requires of every closed registration.
    """
    records = tracked_files("experiments/**/*.json")
    assert records, "no tracked result file; the test would pass vacuously"
    texts = {path: path.read_text(encoding="utf-8") for path in records}
    orphan = [
        name
        for name, status in registrations().items()
        if not status.startswith("open")
        and not any(f'"registered": "{name}"' in text for text in texts.values())
    ]
    assert not orphan, (
        f"{orphan} are registered as finished and no tracked JSON under experiments/ carries "
        '"registered": "<name>". Write the record with agentic_labo.study.write_record, which '
        "has no optional output path, and commit it."
    )


def test_every_result_file_declares_what_it_answers():
    """A result file states its registration, or states why it has none.

    Three forms, and no fourth. A **study** carries `registered`, naming an open or closed section
    of PREREG.md. A **re-analysis** carries `what` and `engine_calls: 0`: it spent nothing, so
    there was nothing to pre-register. **Instrumentation** — a timing, a cost surface, a number
    that fixes a design parameter before a hypothesis exists — spends engine calls and tests no
    hypothesis; it carries `what`, its `engine_calls`, and `why_unregistered`, which is the
    sentence a reader needs in order to believe the first two.

    Added 2026-12-31 with the domain-cost measurement, which is the first file of the third kind.
    The requirement is stricter than the second form, not looser: instrumentation must say what it
    measured, what it spent, and why no registration covers it. A file carrying none of the three
    forms is still a set of numbers with no claim attached, and still fails.
    """
    nameless = []
    for path in tracked_files("experiments/**/*.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            continue
        named = document.get("registered")
        if named is not None:
            if named not in registrations():
                nameless.append(f"{path.relative_to(REPO)} names {named!r}, absent from PREREG.md")
            continue
        if "what" not in document:
            nameless.append(f"{path.relative_to(REPO)} has no registration and no 'what'")
            continue
        calls = document.get("engine_calls")
        if calls == 0:
            continue
        if not isinstance(calls, int) or calls < 0 or not document.get("why_unregistered"):
            nameless.append(
                f"{path.relative_to(REPO)} spends engine calls outside a registration and does "
                "not carry both an integer 'engine_calls' and a 'why_unregistered'"
            )
    assert not nameless, nameless


def test_no_experiment_script_hard_codes_an_absolute_path():
    """A path from one machine makes a script that only this machine can run.

    Measured 2026-12-31: one of three scripts opened with `REPO = Path("/home/<user>/...")`, while
    README.md invites a reader to point the repository at their own model. `Path(__file__)` costs
    one line and is the only form that travels.
    """
    guilty = [
        f"{path.relative_to(REPO)}:{number}"
        for path in sorted(REPO.glob("experiments/*/*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if ("/home/" in line or "/Users/" in line) and not line.lstrip().startswith("#")
    ]
    assert not guilty, (
        f"{guilty} name an absolute path from one machine. Derive it from Path(__file__), or "
        "read it from the environment as config.engine does."
    )
