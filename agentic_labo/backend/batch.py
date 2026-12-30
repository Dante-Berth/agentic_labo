"""Run many prepared runs at once, one process per core, and keep what each one cost.

Three decisions are worth stating, because each of them was a failure mode first.

**One thread per process, one process per core.** The engine scales badly on threads and well on
processes: a batch of N one-thread runs pinned to N distinct cores beats one N-thread run on the
same cores. Pinning is not decoration. Without it the scheduler migrates processes between cores,
each migration costs its cache, and the wall time of the batch stops being comparable between two
batches of the same size — which makes a measured speedup unreadable.

**A retry needs a new seed, or it is not a retry.** The engine is deterministic given its seed, so
re-running a failed run unchanged reproduces the failure exactly and only spends the time twice.
`retries` therefore requires `reseed`: a callable that writes a new settings file carrying a
different seed. A run that failed is also never silently replaced — every attempt is written to
`retries.log` with the reason, because a batch that quietly reseeded away a real bug is worse than
a batch that failed.

**The cost is a measurement.** `cost.csv` holds one row per attempt, including the failed ones.
A budget written into a registration ([PREREG.md](../../PREREG.md)) is a count of engine calls, and
only a record of every call — not of the successful ones — can say whether the budget was kept.
"""

from __future__ import annotations

import csv
import multiprocessing
import os
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path

from agentic_labo.backend.model import ModelDeclaration
from agentic_labo.backend.run import RunResult, run_once
from agentic_labo.config import Engine

COST_CSV = "cost.csv"
RETRIES_LOG = "retries.log"
COST_COLUMNS = ("name", "attempt", "ok", "seconds", "exit_code", "directory", "error")


class BatchConfigurationError(ValueError):
    """The batch as described cannot be run, and running part of it would be misleading."""


@dataclass(frozen=True)
class RunSpec:
    """One engine call, named. The name is what every record keys on, so it must be unique."""

    name: str
    directory: Path
    settings_xml: Path
    rules_csv: Path | None = None
    extra_config: tuple[Path, ...] = ()
    expect_rules: bool = True
    threads: int = 1
    model: ModelDeclaration | None = None
    """The declaration this call drives. Carried into `run.json` and gated on the episode
    count; it travels to the worker process, so it must stay a plain frozen value."""


@dataclass(frozen=True)
class Attempt:
    """What one engine call cost, whether or not it produced a readable run."""

    name: str
    attempt: int
    ok: bool
    seconds: float
    exit_code: int | None
    directory: Path
    error: str | None = None


@dataclass(frozen=True)
class BatchEntry:
    """The fate of one specification: the run if it succeeded, and every attempt it took."""

    name: str
    result: RunResult | None
    attempts: tuple[Attempt, ...] = field(default_factory=tuple)

    @property
    def ok(self) -> bool:
        return self.result is not None

    @property
    def seconds(self) -> float:
        """Everything the specification cost, failed attempts included."""
        return sum(attempt.seconds for attempt in self.attempts)


@dataclass(frozen=True)
class BatchReport:
    """The batch as a whole. `failed` is not an exception: a batch reports, it does not refuse."""

    entries: tuple[BatchEntry, ...]
    workers: int
    cores: tuple[int, ...] | None

    @property
    def done(self) -> tuple[BatchEntry, ...]:
        return tuple(entry for entry in self.entries if entry.ok)

    @property
    def failed(self) -> tuple[BatchEntry, ...]:
        return tuple(entry for entry in self.entries if not entry.ok)

    @property
    def calls(self) -> int:
        """Engine calls spent, which is what a registered budget counts."""
        return sum(len(entry.attempts) for entry in self.entries)

    @property
    def seconds(self) -> float:
        return sum(entry.seconds for entry in self.entries)


_CORES: multiprocessing.SimpleQueue | None = None


def _claim_a_core(queue: multiprocessing.SimpleQueue) -> None:
    """Pin this worker to one core for its whole life, so no run migrates mid-flight."""
    core = queue.get()
    os.sched_setaffinity(0, {core})


def _execute(engine: Engine, spec: RunSpec, timeout: float | None, attempt: int) -> Attempt:
    import time

    started = time.monotonic()
    try:
        result = run_once(
            engine,
            directory=spec.directory,
            settings_xml=spec.settings_xml,
            rules_csv=spec.rules_csv,
            extra_config=spec.extra_config,
            threads=spec.threads,
            expect_rules=spec.expect_rules,
            timeout=timeout,
            overwrite=True,
            model=spec.model,
        )
    except Exception as refused:  # a gate refusal and a crash are both "this run is not readable"
        return Attempt(
            name=spec.name,
            attempt=attempt,
            ok=False,
            seconds=time.monotonic() - started,
            exit_code=None,
            directory=spec.directory,
            error=f"{type(refused).__name__}: {refused}",
        )
    return Attempt(
        name=spec.name,
        attempt=attempt,
        ok=True,
        seconds=result.seconds,
        exit_code=result.exit_code,
        directory=spec.directory,
    )


def available_cores(workers: int) -> tuple[int, ...]:
    """The first `workers` logical CPUs this process is allowed to use, in order.

    Read from the affinity mask rather than from the core count, so a batch started under an
    external pin (a scheduler, a container, a `taskset` wrapper) stays inside it.

    These are **logical** CPUs. On a machine with simultaneous multithreading, CPUs 0 and 1 are
    two threads of one physical core, so six of these are three cores running two runs each.
    `physical_cores` is what a batch wants; this function stays for the case where a caller
    deliberately oversubscribes the threads of one core.
    """
    allowed = sorted(os.sched_getaffinity(0))
    if workers > len(allowed):
        raise BatchConfigurationError(
            f"{workers} workers were asked for and this process may use {len(allowed)} cores "
            f"({allowed}). Oversubscribing makes the wall time of the batch unreadable; ask for "
            f"at most {len(allowed)}."
        )
    return tuple(allowed[:workers])


def _core_of(cpu: int) -> tuple[int, int]:
    """The (socket, core) a logical CPU belongs to, from sysfs. Unknown topology is its own core."""
    base = Path("/sys/devices/system/cpu") / f"cpu{cpu}" / "topology"
    try:
        core = int((base / "core_id").read_text())
        socket = int((base / "physical_package_id").read_text())
    except OSError:
        return (0, cpu)
    return (socket, core)


def physical_cores(workers: int | None = None) -> tuple[int, ...]:
    """One logical CPU per physical core, inside the affinity mask.

    Measured on this laptop: `lscpu -p` reports CPUs 0–11 as six cores with two threads each and
    12–19 as eight single-thread cores. Taking "the first six CPUs" therefore puts two engine
    processes on three cores and leaves three idle — the batch then runs at about half the rate it
    reports workers for, and a speedup measured against it is wrong by that factor.
    """
    allowed = sorted(os.sched_getaffinity(0))
    seen: set[tuple[int, int]] = set()
    chosen = []
    for cpu in allowed:
        where = _core_of(cpu)
        if where in seen:
            continue
        seen.add(where)
        chosen.append(cpu)
    if workers is None:
        return tuple(chosen)
    if workers > len(chosen):
        raise BatchConfigurationError(
            f"{workers} workers were asked for and this process may use {len(chosen)} physical "
            f"cores ({chosen}). Two runs on the two threads of one core do not run twice as fast; "
            f"ask for at most {len(chosen)}, or pass `cores` to oversubscribe on purpose."
        )
    return tuple(chosen[:workers])


def run_batch(
    engine: Engine,
    specs: Iterable[RunSpec],
    *,
    workers: int = 1,
    timeout: float | None = None,
    cores: Sequence[int] | None = None,
    retries: int = 0,
    reseed: Callable[[RunSpec, int], RunSpec] | None = None,
    record: Path | None = None,
) -> BatchReport:
    """Run every specification, pinned, and write `cost.csv` and `retries.log` into `record`.

    `reseed(spec, attempt)` returns the specification of the next attempt. It must write a settings
    file with a different seed; returning the same file is allowed only in a test, and is never
    useful, because the engine is deterministic given its seed.
    """
    ordered = list(specs)
    names = [spec.name for spec in ordered]
    if len(set(names)) != len(names):
        duplicated = sorted({name for name in names if names.count(name) > 1})
        raise BatchConfigurationError(
            f"these names occur more than once: {duplicated}. Every record in cost.csv is keyed on "
            "the name, so two runs sharing one name cannot be told apart afterwards."
        )
    if workers < 1:
        raise BatchConfigurationError(f"workers={workers}; a batch runs at least one process")
    if retries < 0:
        raise BatchConfigurationError(f"retries={retries}")
    if retries and reseed is None:
        raise BatchConfigurationError(
            "retries were asked for with no `reseed`. The engine is deterministic given its seed, "
            "so an unchanged retry reproduces the failure and only spends the time twice."
        )

    chosen = tuple(cores) if cores is not None else physical_cores(workers)
    if len(chosen) < workers:
        raise BatchConfigurationError(
            f"{workers} workers and {len(chosen)} cores: a worker without a core of its own shares "
            "one, and the batch wall time stops being comparable."
        )

    entries: dict[str, BatchEntry] = {name: BatchEntry(name=name, result=None) for name in names}
    results: dict[str, RunResult] = {}
    pending = {spec.name: spec for spec in ordered}
    attempt_number = 1

    while pending:
        outcomes = _one_round(
            engine, list(pending.values()), workers, chosen, timeout, attempt_number
        )
        next_round: dict[str, RunSpec] = {}
        for spec, attempt, result in outcomes:
            entry = entries[spec.name]
            entries[spec.name] = replace(entry, attempts=entry.attempts + (attempt,))
            if result is not None:
                results[spec.name] = result
            elif attempt_number <= retries and reseed is not None:
                next_round[spec.name] = reseed(spec, attempt_number)
        pending = next_round
        attempt_number += 1

    final = tuple(
        replace(entries[name], result=results.get(name)) for name in names
    )
    report = BatchReport(entries=final, workers=workers, cores=chosen)
    if record is not None:
        write_cost(record, report)
        write_retries(record, report)
    return report


def _one_round(
    engine: Engine,
    specs: list[RunSpec],
    workers: int,
    cores: tuple[int, ...],
    timeout: float | None,
    attempt_number: int,
) -> list[tuple[RunSpec, Attempt, RunResult | None]]:
    """One pass over the specifications. Re-reads each run's record to rebuild its RunResult.

    A `RunResult` is rebuilt in the parent from `run.json` rather than returned from the worker,
    so that what the caller receives is what was written to disk — the two cannot disagree.
    """
    from agentic_labo.backend.run import RUN_RECORD

    if workers == 1:
        attempts = [_execute(engine, spec, timeout, attempt_number) for spec in specs]
    else:
        queue: multiprocessing.SimpleQueue = multiprocessing.get_context("fork").SimpleQueue()
        for core in cores[:workers]:
            queue.put(core)
        with ProcessPoolExecutor(
            max_workers=workers,
            mp_context=multiprocessing.get_context("fork"),
            initializer=_claim_a_core,
            initargs=(queue,),
        ) as pool:
            attempts = list(
                pool.map(_execute, [engine] * len(specs), specs, [timeout] * len(specs),
                         [attempt_number] * len(specs))
            )

    out = []
    for spec, attempt in zip(specs, attempts, strict=True):
        result = None
        if attempt.ok:
            record_path = spec.directory / RUN_RECORD
            result = _result_from_record(record_path, spec)
        out.append((spec, attempt, result))
    return out


def _result_from_record(record_path: Path, spec: RunSpec) -> RunResult:
    import json

    written = json.loads(record_path.read_text())
    return RunResult(
        directory=Path(written["directory"]),
        argv=tuple(written["argv"]),
        exit_code=written["exit_code"],
        seconds=written["seconds"],
        branch=written["branch"],
        commit=written["commit"],
        dirty=written["dirty"],
        threads=written["threads"],
        rules_declared=written["rules_declared"],
        rules_added=written["rules_added"],
        gate_a=written["gate_a"],
        model=written.get("model"),
        episodes=written.get("episodes", -1),
        gate_d=written.get("gate_d", "gate D not requested"),
    )


def write_cost(directory: Path, report: BatchReport) -> Path:
    """One row per attempt, failed attempts included. Appends if the file already exists."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / COST_CSV
    fresh = not path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.writer(handle)
        if fresh:
            writer.writerow(COST_COLUMNS)
        for entry in report.entries:
            for attempt in entry.attempts:
                writer.writerow(
                    (
                        attempt.name,
                        attempt.attempt,
                        int(attempt.ok),
                        f"{attempt.seconds:.3f}",
                        "" if attempt.exit_code is None else attempt.exit_code,
                        attempt.directory,
                        attempt.error or "",
                    )
                )
    return path


def write_retries(directory: Path, report: BatchReport) -> Path | None:
    """Every failed attempt, with its reason. No failures means no file, so its presence is news."""
    failures = [
        attempt
        for entry in report.entries
        for attempt in entry.attempts
        if not attempt.ok
    ]
    if not failures:
        return None
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / RETRIES_LOG
    # One failed attempt is one line, so the file can be counted and grepped. A gate refusal is
    # several lines long; the full text stays in cost.csv, which quotes it.
    lines = [
        f"{attempt.name} attempt {attempt.attempt} failed in {attempt.seconds:.1f} s: "
        + " | ".join(part.strip() for part in (attempt.error or "").splitlines() if part.strip())
        for attempt in failures
    ]
    with path.open("a") as handle:
        handle.write("\n".join(lines) + "\n")
    return path
