"""The batch runner, against the same stand-in engine as `test_run.py`.

Every refusal is tested before the case it protects, because each refusal exists for a batch that
ran and whose result could not be read afterwards: two runs under one name, a retry that could
only reproduce its own failure, more workers than cores.

The failing run here is not a crash. Its settings file declares no ruleset, so gate A refuses it
while the engine exits 0 — the same silent failure `test_run.py` reproduces, used here to drive the
retry path.
"""

from __future__ import annotations

import csv
import os
from dataclasses import replace
from pathlib import Path

import pytest

from agentic_labo.backend.batch import (
    COST_CSV,
    RETRIES_LOG,
    BatchConfigurationError,
    RunSpec,
    available_cores,
    run_batch,
)
from agentic_labo.tests.test_run import SETTINGS_XML, fake_engine, inputs, stand_in  # noqa: F401

NO_RULES_XML = SETTINGS_XML.replace('enabled="true"', 'enabled="false"', 1)


@pytest.fixture
def engine(tmp_path, stand_in):  # noqa: F811
    return fake_engine(stand_in.parent)


def specs_for(tmp_path, inputs, names):  # noqa: F811
    xml, csv_path = inputs
    return [
        RunSpec(
            name=name,
            directory=tmp_path / "batch" / name,
            settings_xml=xml,
            rules_csv=csv_path,
        )
        for name in names
    ]


# --------------------------------------------------------------------------------------------
# What the batch refuses to start
# --------------------------------------------------------------------------------------------


def test_two_runs_may_not_share_one_name(tmp_path, inputs, engine):  # noqa: F811
    duplicated = specs_for(tmp_path, inputs, ["a", "a", "b"])
    with pytest.raises(BatchConfigurationError) as refused:
        run_batch(engine, duplicated, workers=1)
    assert "a" in str(refused.value) and "cost.csv" in str(refused.value)


def test_a_batch_runs_at_least_one_process(tmp_path, inputs, engine):  # noqa: F811
    with pytest.raises(BatchConfigurationError):
        run_batch(engine, specs_for(tmp_path, inputs, ["a"]), workers=0)


def test_a_retry_without_a_new_seed_is_refused(tmp_path, inputs, engine):  # noqa: F811
    with pytest.raises(BatchConfigurationError) as refused:
        run_batch(engine, specs_for(tmp_path, inputs, ["a"]), workers=1, retries=1)
    assert "deterministic" in str(refused.value)


def test_more_workers_than_cores_is_refused():
    allowed = len(os.sched_getaffinity(0))
    with pytest.raises(BatchConfigurationError) as refused:
        available_cores(allowed + 1)
    assert str(allowed) in str(refused.value)


def test_the_cores_come_from_the_affinity_mask_not_the_core_count():
    allowed = sorted(os.sched_getaffinity(0))
    assert available_cores(1) == (allowed[0],)
    assert available_cores(len(allowed)) == tuple(allowed)


# --------------------------------------------------------------------------------------------
# A batch that works
# --------------------------------------------------------------------------------------------


def test_three_runs_one_worker(tmp_path, inputs, engine):  # noqa: F811
    report = run_batch(engine, specs_for(tmp_path, inputs, ["a", "b", "c"]), workers=1)
    assert len(report.done) == 3 and report.failed == ()
    assert report.calls == 3
    assert all(entry.result is not None for entry in report.entries)
    assert all(entry.result.rules_added == entry.result.rules_declared for entry in report.entries)


def test_each_run_keeps_its_own_directory(tmp_path, inputs, engine):  # noqa: F811
    report = run_batch(engine, specs_for(tmp_path, inputs, ["a", "b"]), workers=1)
    produced = {entry.name: entry.result.directory for entry in report.entries}
    assert produced["a"] != produced["b"]
    assert (produced["a"] / "config").is_dir() and (produced["b"] / "config").is_dir()


def test_two_workers_run_the_same_batch(tmp_path, inputs, engine):  # noqa: F811
    if len(os.sched_getaffinity(0)) < 2:
        pytest.skip("one core available")
    report = run_batch(engine, specs_for(tmp_path, inputs, ["a", "b", "c", "d"]), workers=2)
    assert len(report.done) == 4 and report.workers == 2 and len(report.cores) >= 2


def test_the_result_is_rebuilt_from_what_was_written(tmp_path, inputs, engine):  # noqa: F811
    report = run_batch(engine, specs_for(tmp_path, inputs, ["a"]), workers=1)
    entry = report.entries[0]
    assert entry.result.branch == "accelerated" and entry.result.threads == 1
    assert (Path(entry.result.directory) / "run.json").is_file()


# --------------------------------------------------------------------------------------------
# A batch that partly fails
# --------------------------------------------------------------------------------------------


def broken(tmp_path, inputs, name):  # noqa: F811
    """A specification whose ruleset is disabled: the engine exits 0 and gate A refuses it."""
    xml, csv_path = inputs
    disabled = tmp_path / "model" / f"{name}_no_rules.xml"
    disabled.write_text(NO_RULES_XML)
    return RunSpec(
        name=name,
        directory=tmp_path / "batch" / name,
        settings_xml=disabled,
        rules_csv=csv_path,
    )


def test_a_failed_run_is_reported_not_raised(tmp_path, inputs, engine):  # noqa: F811
    mixed = [*specs_for(tmp_path, inputs, ["good"]), broken(tmp_path, inputs, "bad")]
    report = run_batch(engine, mixed, workers=1, record=tmp_path / "record")
    assert [entry.name for entry in report.failed] == ["bad"]
    assert [entry.name for entry in report.done] == ["good"]
    assert "gate A" in report.failed[0].attempts[0].error


def test_a_failure_writes_the_retries_log(tmp_path, inputs, engine):  # noqa: F811
    run_batch(engine, [broken(tmp_path, inputs, "bad")], workers=1, record=tmp_path / "record")
    written = (tmp_path / "record" / RETRIES_LOG).read_text()
    assert written.count("\n") == 1 and "bad attempt 1 failed" in written


def test_no_failure_means_no_retries_log(tmp_path, inputs, engine):  # noqa: F811
    run_batch(engine, specs_for(tmp_path, inputs, ["a"]), workers=1, record=tmp_path / "record")
    assert not (tmp_path / "record" / RETRIES_LOG).exists()


def test_a_reseeded_retry_can_succeed(tmp_path, inputs, engine):  # noqa: F811
    xml, _ = inputs

    def reseed(spec, attempt):
        return replace(spec, settings_xml=xml)

    report = run_batch(
        engine,
        [broken(tmp_path, inputs, "bad")],
        workers=1,
        retries=1,
        reseed=reseed,
        record=tmp_path / "record",
    )
    entry = report.entries[0]
    assert entry.ok and len(entry.attempts) == 2 and report.calls == 2
    assert [attempt.ok for attempt in entry.attempts] == [False, True]


def test_retries_stop_at_the_declared_number(tmp_path, inputs, engine):  # noqa: F811
    def reseed(spec, attempt):
        return spec                                   # still broken: the next attempt also fails

    report = run_batch(
        engine, [broken(tmp_path, inputs, "bad")], workers=1, retries=2, reseed=reseed
    )
    assert not report.entries[0].ok and len(report.entries[0].attempts) == 3


# --------------------------------------------------------------------------------------------
# The cost record
# --------------------------------------------------------------------------------------------


def rows_of(record: Path):
    with (record / COST_CSV).open() as handle:
        return list(csv.DictReader(handle))


def test_cost_holds_one_row_per_attempt_failures_included(tmp_path, inputs, engine):  # noqa: F811
    xml, _ = inputs

    def reseed(spec, attempt):
        return replace(spec, settings_xml=xml)

    record = tmp_path / "record"
    run_batch(
        engine,
        [*specs_for(tmp_path, inputs, ["good"]), broken(tmp_path, inputs, "bad")],
        workers=1,
        retries=1,
        reseed=reseed,
        record=record,
    )
    rows = rows_of(record)
    assert len(rows) == 3
    assert [(row["name"], row["attempt"], row["ok"]) for row in rows] == [
        ("good", "1", "1"),
        ("bad", "1", "0"),
        ("bad", "2", "1"),
    ]
    assert all(float(row["seconds"]) >= 0.0 for row in rows)


def test_cost_appends_so_a_second_batch_does_not_erase_the_first(tmp_path, inputs, engine):  # noqa: F811
    record = tmp_path / "record"
    run_batch(engine, specs_for(tmp_path, inputs, ["a"]), workers=1, record=record)
    run_batch(engine, specs_for(tmp_path, inputs, ["b"]), workers=1, record=record)
    assert [row["name"] for row in rows_of(record)] == ["a", "b"]


def test_the_batch_seconds_include_the_failed_attempts(tmp_path, inputs, engine):  # noqa: F811
    report = run_batch(
        engine,
        [*specs_for(tmp_path, inputs, ["good"]), broken(tmp_path, inputs, "bad")],
        workers=1,
    )
    assert report.seconds == sum(entry.seconds for entry in report.entries)
    assert report.failed[0].seconds > 0.0


# --------------------------------------------------------------------------------------------
# One worker per physical core, not per thread of a core
# --------------------------------------------------------------------------------------------


def test_physical_cores_are_a_subset_of_the_affinity_mask():
    from agentic_labo.backend.batch import physical_cores

    allowed = set(os.sched_getaffinity(0))
    chosen = physical_cores()
    assert set(chosen) <= allowed and len(chosen) == len(set(chosen))
    assert chosen == tuple(sorted(chosen))


def test_physical_cores_never_takes_two_threads_of_one_core():
    from agentic_labo.backend.batch import _core_of, physical_cores

    chosen = physical_cores()
    places = [_core_of(cpu) for cpu in chosen]
    assert len(set(places)) == len(places)


def test_more_workers_than_physical_cores_is_refused():
    from agentic_labo.backend.batch import physical_cores

    with pytest.raises(BatchConfigurationError) as refused:
        physical_cores(len(physical_cores()) + 1)
    assert "physical" in str(refused.value)


def test_a_batch_without_cores_pins_one_worker_per_physical_core(tmp_path, inputs, engine):  # noqa: F811
    from agentic_labo.backend.batch import physical_cores

    if len(physical_cores()) < 2:
        pytest.skip("one physical core available")
    report = run_batch(engine, specs_for(tmp_path, inputs, ["a", "b"]), workers=2)
    assert report.cores == physical_cores(2)
