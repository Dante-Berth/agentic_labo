"""The harness's own invariants, tested without an engine.

`open_experiment` and `evaluate` start processes and are exercised by the integration tests. What
is tested here is everything that can be wrong *arithmetically*: which seed goes to which stream,
where the middle of a prior is, which registrations a study may run, and what a result file is
allowed to claim about itself. Each test names the measured failure it exists to prevent.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pytest

from agentic_labo.backend.model import DeclarationReport, ModelDeclaration
from agentic_labo.config import Engine
from agentic_labo.explore import Parameter, Space
from agentic_labo.study import (
    STAMPED,
    Study,
    StudyRefused,
    registration_status,
    seeds_for,
    write_record,
    zero_cost_baselines,
)

SPACE = Space(
    (
        Parameter(name="rate", low=1.0e-3, high=4.0e-3, log=True),
        Parameter(name="adhesion", low=0.1, high=2.0),
    )
)


def a_study(tmp_path: Path, *, registration: str = "R9") -> Study:
    """A Study with no engine behind it. Everything tested here is downstream of the run."""
    declaration = ModelDeclaration(
        name="a-model",
        engine="physicell",
        engine_version="1.14.2",
        episodes_per_call=4,
        files_root="files",
        settings="PhysiCell_settings.xml",
        rules="cell_rules.csv",
        cells="cells.csv",
        cell_types=("tumor",),
        substrates=("oxygen",),
        rule_count=7,
        cell_rows=3,
        owned=True,
        digests={"settings": "sha256:abc"},
    )
    report = DeclarationReport(
        declaration=declaration,
        found_engine_version="1.14.2",
        found_cell_types=("tumor",),
        found_substrates=("oxygen",),
        found_rule_count=7,
        found_cell_rows=3,
        disagreements=(),
        found_digests={"settings": "sha256:abc"},
    )
    return Study(
        registration=registration,
        engine=Engine(root=tmp_path / "engine", branch="main", commit="d5a7016a", dirty=False),
        declaration=declaration,
        report=report,
        files=(tmp_path / "s.xml", tmp_path / "r.csv", tmp_path / "c.csv"),
        work=tmp_path / "work",
        record=tmp_path / "work" / "record",
        out=tmp_path / "out.json",
        keep=False,
        started=time.monotonic(),
    )


# --- seeds ---------------------------------------------------------------------------------


def test_two_methods_share_the_noise_stream_and_never_the_search_stream():
    """The asymmetry is the design, not an accident, so it is the first thing tested.

    Measured 2026-12-31: three studies gave both methods `default_rng(SEARCH_SEED + replicate)`,
    so the evolution strategy's first generation *was* the random search's first batch -- 6 of 40
    points identical in every replicate of R1, R2 and R3, which makes the comparison partly a
    comparison of a method against itself.
    """
    for replicate in range(5):
        noise_a, search_a = seeds_for("R4", replicate=replicate, method="random")
        noise_b, search_b = seeds_for("R4", replicate=replicate, method="evolution")
        assert noise_a == noise_b, "the methods must face the same noisy observation; that is the"
        assert search_a != search_b, "two methods sharing a search stream share their proposals"


def test_every_stream_of_a_study_differs_from_every_other():
    labels = [
        seeds_for(registration, replicate=replicate, method=method)[1]
        for registration in ("R1", "R4")
        for replicate in range(5)
        for method in ("random", "evolution")
    ]
    assert len(set(labels)) == len(labels), "two search streams collided"


def test_a_seed_is_a_function_of_its_label_alone():
    """Reproducible across processes: hashed, never drawn, never derived from the clock."""
    assert seeds_for("R4", replicate=2, method="random") == seeds_for(
        "R4", replicate=2, method="random"
    )
    assert seeds_for("R4", replicate=2, method="random") != seeds_for(
        "R5", replicate=2, method="random"
    )


# --- the middle of a prior ------------------------------------------------------------------


def test_the_centre_of_a_log_parameter_is_geometric():
    """Measured: an analysis script decided the geometry with `if name == "rate"`.

    Renaming the parameter would have turned a geometric centre into an arithmetic one, silently,
    in the number three studies' rankings were compared against. 2.0e-3 is the geometric centre of
    [1e-3, 4e-3]; 2.5e-3 is the arithmetic one, and is also R1's truth, which is the coincidence
    that hid the problem.
    """
    centre = SPACE.centre()
    assert centre[0] == pytest.approx(2.0e-3)
    assert centre[1] == pytest.approx(1.05)


def test_the_centre_is_the_middle_of_the_unit_cube():
    """Whatever the geometry, the centre is `from_unit(0.5)`, so the two cannot drift apart."""
    space = Space(
        (
            Parameter(name="a", low=2.0, high=200.0, log=True),
            Parameter(name="b", low=-5.0, high=11.0),
        )
    )
    assert space.centre() == pytest.approx(space.from_unit(np.full((1, 2), 0.5))[0])


def test_the_zero_cost_baseline_is_scored_against_the_truth_it_is_given():
    baselines = zero_cost_baselines(SPACE, np.array([1.236e-3, 0.40]))
    assert baselines["prior_centre"]["point"] == pytest.approx([2.0e-3, 1.05])
    # The two numbers R4 registered before this code existed.
    assert baselines["prior_centre"]["relative_error"] == pytest.approx([0.618, 1.625], abs=1e-3)


# --- which registrations a study may run -------------------------------------------------------


def test_a_registration_is_read_from_the_heading_that_declares_it(tmp_path: Path):
    prereg = tmp_path / "PREREG.md"
    prereg.write_text(
        "# Registrations\n\n"
        "## Format\n\n"
        "## R<n> — <title>            (registered <date>, status: open | closed)\n\n"
        "## R1 — A closed one (registered 2026-12-29, status: closed 2026-12-30, **partial**)\n\n"
        "## R4 — An open one (registered 2026-12-31, status: open)\n",
        encoding="utf-8",
    )
    assert registration_status("R4", prereg=prereg) == "open"
    assert registration_status("R1", prereg=prereg).startswith("closed")
    assert registration_status("R7", prereg=prereg) is None
    # The format block's own placeholder must not be read as a registration.
    assert registration_status("R<n>", prereg=prereg) is None


def test_the_repositorys_own_registrations_parse():
    """A regex that silently matches nothing would make every check above pass vacuously."""
    assert registration_status("R1") is not None
    assert registration_status("R99") is None


# --- what a result file may claim about itself ---------------------------------------------


def test_a_study_cannot_write_its_own_provenance(tmp_path: Path):
    """A study that can write its own `model` block can write a green one over a red run."""
    study = a_study(tmp_path)
    for stamped in STAMPED:
        with pytest.raises(StudyRefused, match="stamps itself"):
            write_record(study, {stamped: "mine"})


def test_the_record_carries_the_engine_the_model_and_the_log_flags(tmp_path: Path):
    """The three facts whose absence made earlier numbers unattributable.

    Measured: R1 and R2 recorded the engine and not the model, so neither of their numbers can name
    what it was measured on without reading a commit date; and no result file recorded each
    parameter's `log` flag, so a reader recomputing the prior's centre had to guess the geometry.
    """
    study = a_study(tmp_path)
    written = write_record(
        study, {"replicates": [{"replicate": 0}]}, space=SPACE, truth=np.array([1.236e-3, 0.40])
    )
    document = json.loads(written.read_text())
    assert document["registered"] == "R9"
    assert document["engine"]["commit"] == "d5a7016a"
    assert document["model"]["name"] == "a-model"
    assert document["model"]["gate_d_ok"] is True
    assert document["model"]["episodes_per_call"] == 4
    assert document["space"]["log"] == [True, False]
    assert document["baselines"]["prior_centre"]["point"] == pytest.approx([2.0e-3, 1.05])
    assert document["wall_seconds"] >= 0.0


def test_a_truth_without_a_space_is_refused(tmp_path: Path):
    """Scoring a baseline needs the prior's geometry. Guessing it is the defect, not a fallback."""
    with pytest.raises(StudyRefused, match="no space"):
        write_record(a_study(tmp_path), {"x": 1}, truth=np.array([1.0, 2.0]))


def test_the_output_path_is_not_optional(tmp_path: Path):
    """`write_record` takes the path from the Study, so there is no `--out` to leave as None.

    Measured 2026-12-31: a probe whose `--out` defaulted to None spent 53 engine calls, closed a
    research direction, and wrote no record at all; its table survives only as prose retyped into a
    log. The signature is the fix: a Study without an `out` cannot be built.
    """
    study = a_study(tmp_path)
    assert study.out == tmp_path / "out.json"
    assert write_record(study, {"x": 1}) == study.out
