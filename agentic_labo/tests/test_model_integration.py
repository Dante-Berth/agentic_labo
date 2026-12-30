"""Gate D against the real checkout: the declared model is the model on disk.

Deselected by default, like every test that needs an engine:

    PHYSICELL_ROOT=/path/to/checkout uv run pytest -m integration -q

A unit test can only show that the gate refuses what it was built to refuse. Only this one shows
that the declaration shipped in `models/` is **true**, which is the whole claim it makes.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic_labo.backend.model import (
    ModelDeclarationError,
    check_declaration,
    open_study,
    read_declaration,
    resolve_files,
)
from agentic_labo.config import engine as find_engine

MODELS = Path(__file__).resolve().parents[2] / "models"

pytestmark = pytest.mark.integration

DECLARED = sorted(p for p in MODELS.iterdir() if p.is_dir()) if MODELS.is_dir() else []


@pytest.fixture(scope="module")
def found():
    return find_engine()


@pytest.mark.parametrize("folder", DECLARED)
def test_every_declared_model_agrees_with_the_engine_on_disk(folder, found):
    declaration = read_declaration(folder)
    settings, rules, cells = resolve_files(declaration, engine_root=found.root)
    for path in (settings, rules, cells):
        assert path.is_file(), f"{declaration.name} declares {path}, which does not exist"

    report = check_declaration(
        declaration,
        engine=found,
        settings_xml_text=settings.read_text(),
        rules_csv_text=rules.read_text(),
        cells_csv_text=cells.read_text(),
        files={"settings": settings, "rules": rules, "cells": cells},
        refuse=False,
    )
    assert report.ok, f"{declaration.name}: " + "; ".join(report.disagreements)


@pytest.mark.parametrize("folder", DECLARED)
def test_a_borrowed_model_is_never_written(folder, found):
    """The one promise a borrowed model makes. Checked as mtimes, not as intention."""
    declaration = read_declaration(folder)
    if declaration.owned:
        pytest.skip(f"{declaration.name} owns its files")
    before = [p.stat().st_mtime_ns for p in resolve_files(declaration, engine_root=found.root)]
    settings, rules, cells = resolve_files(declaration, engine_root=found.root)
    check_declaration(
        declaration,
        engine=found,
        settings_xml_text=settings.read_text(),
        rules_csv_text=rules.read_text(),
        cells_csv_text=cells.read_text(),
        files={"settings": settings, "rules": rules, "cells": cells},
    )
    after = [p.stat().st_mtime_ns for p in resolve_files(declaration, engine_root=found.root)]
    assert before == after


@pytest.mark.parametrize("model", [p.name for p in DECLARED])
def test_open_study_is_the_one_call_a_study_makes(model, found):
    """What a study script should do on its first line, exercised against the real checkout.

    R1 spent 2.5 h of engine time without this call. It resolves the declared files, confronts
    every named field and every digest with the disk, and hands back the model the study is then
    allowed to drive.
    """
    declaration, report = open_study(model, engine=found, models_root=MODELS)
    assert declaration.name == model
    assert report.ok, report.disagreements
    assert report.found_digests == declaration.digests


def test_open_study_names_a_model_that_does_not_exist(found):
    with pytest.raises(ModelDeclarationError):
        open_study("no-such-model", engine=found, models_root=MODELS)
