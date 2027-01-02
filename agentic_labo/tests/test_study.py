"""The harness's own invariants, tested without an engine.

`open_experiment` and `evaluate` start processes and are exercised by the integration tests. What
is tested here is everything that can be wrong *arithmetically*: which seed goes to which stream,
where the middle of a prior is, which registrations a study may run, and what a result file is
allowed to claim about itself. Each test names the measured failure it exists to prevent.
"""

from __future__ import annotations

import json
import time
from contextlib import suppress
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from agentic_labo.backend.gates import DoseReport, RepeatReport
from agentic_labo.backend.model import DeclarationReport, ModelDeclaration
from agentic_labo.config import Engine
from agentic_labo.explore import Parameter, Space
from agentic_labo.study import (
    STAMPED,
    Confirmation,
    Study,
    StudyRefused,
    confirm_gates,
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


# --- what travels to a run's config ------------------------------------------------------------


def test_every_declared_arm_travels_to_the_run_and_not_only_the_one_the_settings_name(
    tmp_path: Path,
):
    """Measured 2026-12-31 on `models/tme-cold`, whose three arms are three `cells` files.

    `evaluate` shipped `files[2]` alone. A study that drives an arm names it inside the settings
    XML, so the engine would have opened `cells_excluded.csv` in a `config/` that held only
    `cells.csv` -- a run with no initial condition, which PhysiCell reports as zero cells loaded
    and not as an error.
    """
    study = a_study(tmp_path)
    assert study.config == (tmp_path / "c.csv",)

    with_arms = replace(study, variants=(tmp_path / "a.csv", tmp_path / "b.csv"))
    assert with_arms.config == (tmp_path / "c.csv", tmp_path / "a.csv", tmp_path / "b.csv")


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


# --- gates B and C, as a step a study opens with ------------------------------------------


def a_confirmation() -> Confirmation:
    return Confirmation(
        repeat=RepeatReport(
            compared=12,
            identical=tuple(f"output/f{i}.mat" for i in range(11)),
            differing=(),
            provenance_only=("output/initial.xml",),
            only_in_first=(),
            only_in_second=(),
        ),
        dose=DoseReport(
            substrate="drug_1",
            voxels=4096,
            reached=312,
            peak=0.41,
            mean=0.004,
            region_voxels=256,
            region_reached=240,
            region_peak=0.41,
            outside_peak=0.02,
        ),
        seconds=61.5,
    )


def writes_threads(count: int):
    """A `write_settings` that declares `count` OpenMP threads, and nothing else."""

    def write(stock: Path, destination: Path, point, seed) -> Path:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            f"<PhysiCell_settings><parallel><omp_num_threads>{count}"
            "</omp_num_threads></parallel></PhysiCell_settings>",
            encoding="utf-8",
        )
        return destination

    return write


def test_gate_b_is_refused_before_the_run_when_the_settings_declare_several_threads(
    tmp_path: Path,
):
    """Above one thread the comparison fails for a reason that is not the model.

    Multi-cell-per-voxel secretion is order dependent above one OpenMP thread, upstream included.
    A gate B run at eight threads reports a red model and means a red thread count, which is the
    worst kind of verdict: it looks like a finding. The refusal comes before the engine call, so
    this test needs no engine.
    """
    with pytest.raises(StudyRefused, match="one thread only"):
        confirm_gates(
            a_study(tmp_path),
            np.array([2.0e-3, 1.0]),
            write_settings=writes_threads(8),
        )


def test_one_thread_passes_the_thread_test_and_reaches_the_engine(tmp_path: Path):
    """The same call at one thread gets past the refusal; what stops it next is the fake engine."""
    with pytest.raises(Exception) as failure:
        confirm_gates(
            a_study(tmp_path),
            np.array([2.0e-3, 1.0]),
            write_settings=writes_threads(1),
        )
    assert "one thread only" not in str(failure.value)


def test_the_two_confirmation_settings_share_one_basename(tmp_path: Path):
    """Gate B compares file names, and the engine names its own copy after the settings file.

    Measured on R6: written as `confirm_a.xml` and `confirm_b.xml`, the pair makes the engine write
    `episode*/confirm_a.xml` on one side and `episode*/confirm_b.xml` on the other, and gate B
    refuses four files "present on one side only" while the model repeated perfectly. The two must
    therefore differ by directory, never by name.
    """
    seen: list[Path] = []

    def write(stock: Path, destination: Path, point, seed) -> Path:
        seen.append(destination)
        return writes_threads(1)(stock, destination, point, seed)

    # The fake engine stops the call; what is under test is what was written before it ran.
    with suppress(Exception):
        confirm_gates(a_study(tmp_path), np.array([2.0e-3, 1.0]), write_settings=write)

    assert len(seen) == 2
    assert seen[0].name == seen[1].name
    assert seen[0].parent != seen[1].parent


def test_the_record_states_that_gates_b_and_c_were_not_requested(tmp_path: Path):
    """Absent is not the same as not requested, and the file has to say which.

    Gate D spent 800 engine calls recorded as "not requested" while three documents said it ran.
    The block is written either way so that reading the file answers the question.
    """
    write_record(a_study(tmp_path), {"x": 1})
    document = json.loads((tmp_path / "out.json").read_text())
    assert document["gates"] == {
        "requested": False,
        "why": "the study did not call confirm_gates",
    }


def test_the_record_carries_what_gates_b_and_c_measured(tmp_path: Path):
    """The verdict outlives the run tree, which `drop_frames` deletes minutes later."""
    write_record(a_study(tmp_path), {"x": 1}, confirmation=a_confirmation())
    gates = json.loads((tmp_path / "out.json").read_text())["gates"]
    assert gates["requested"] is True
    assert gates["repeat"] == {
        "compared": 12,
        "identical": 11,
        "provenance_only": 1,
        "differing": 0,
    }
    assert gates["dose"]["substrate"] == "drug_1"
    assert gates["dose"]["reached"] == 312
    assert gates["dose"]["region_reached"] == 240
    assert gates["seconds"] == pytest.approx(61.5)


def test_a_study_cannot_write_its_own_gate_block(tmp_path: Path):
    """`gates` is stamped, like `model`: a study that writes it can write a green one."""
    assert "gates" in STAMPED
    with pytest.raises(StudyRefused, match="gates"):
        write_record(a_study(tmp_path), {"gates": {"requested": True}})


def _frame(n: int = 4):
    from agentic_labo.results.microenvironment import Frame

    axis = np.arange(n, dtype=float)
    x, y = np.meshgrid(axis, axis)
    return Frame(
        source="fake",
        x=x.ravel(),
        y=y.ravel(),
        z=np.zeros(n * n),
        volume=np.ones(n * n),
        substrates={"signal": np.zeros(n * n)},
    )


def test_a_region_given_as_a_function_is_resolved_against_the_frame():
    from agentic_labo.study import resolve_region

    frame = _frame()
    mask = resolve_region(lambda f: f.within(1.0, centre=(0.0, 0.0)), frame)
    assert mask.dtype == bool and mask.sum() == 3


def test_a_region_function_of_the_wrong_length_is_refused_with_both_counts():
    from agentic_labo.study import resolve_region

    with pytest.raises(StudyRefused, match="returned 5 voxels for a frame of 16"):
        resolve_region(lambda f: np.ones(5, dtype=bool), _frame())


def test_a_static_region_or_none_passes_through_unchanged():
    from agentic_labo.study import resolve_region

    mask = np.ones(16, dtype=bool)
    assert resolve_region(mask, _frame()) is mask
    assert resolve_region(None, _frame()) is None
