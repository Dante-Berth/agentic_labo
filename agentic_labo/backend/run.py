"""One run: build a working directory, execute the engine in it, gate the result.

The run directory is the interface. `backend/` produces it, `summaries/` is handed its parsed
content and never its path (`.claude/rules/code_philosophy.md`). Its shape is fixed here so that a
reader written later does not have to guess:

    <runs>/<name>/
        config/            the XML, the rules CSV and cells.csv, COPIED in
        output/            whatever the engine writes
        stdout.log         the engine's own output, kept whether the run passed or failed
        run.json           branch, commit, cwd, argv, seconds, exit code, gate A's verdict

**Why the configuration is copied and the `<folder>` rewritten.** PhysiCell resolves the rules CSV
relative to its working directory, and the stock `PhysiCell_settings.xml` declares
`<folder>./config</folder>`. Executed from anywhere but the checkout root, that path does not
resolve, the engine prints one warning, loads zero rules and finishes — an untreated run wearing a
treated label ([LAW L2](../../LAWS.md)). Copying the configuration into the run directory and
rewriting `<folder>` to `./config` makes the path resolve from the one cwd we control. The rewrite
is not trusted either: gate A still compares the counts afterwards, because this module cannot
prove what the engine did, only read what it said.

**Placement.** One process per pinned core, one thread per process, never a nested pool. A batch is
a pool of these, not a thread count raised — the PhD's asynchronous-stepping gain was 1.06, 1.12
and 1.33 at 2, 4 and 8 workers with one thread each, while an earlier 4.1% figure was
thread-confounded, i.e. produced by the machine rather than the method.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from agentic_labo.backend.gates import RulesReport, check_rules_loaded
from agentic_labo.backend.model import ModelDeclaration, check_episodes
from agentic_labo.config import Engine

FOLDER = re.compile(r"(<folder>)(.*?)(</folder>)", re.DOTALL)
FILENAME = re.compile(r"<filename>(.*?)</filename>", re.DOTALL)
STDOUT_LOG = "stdout.log"
RUN_RECORD = "run.json"
LOCAL_CONFIG = "./config"


class RunDirectoryError(RuntimeError):
    """The working directory could not be built, so nothing was executed."""


class EngineNotBuiltError(RuntimeError):
    """The engine binary is missing or not executable. A branch switch invalidates the build."""


class RunFailedError(RuntimeError):
    """The engine was executed and did not finish. The directory is kept for reading."""


@dataclass(frozen=True)
class RunResult:
    """What one run produced. Written to `run.json` next to the output it describes."""

    directory: str
    argv: tuple[str, ...]
    exit_code: int
    seconds: float
    branch: str | None
    commit: str | None
    dirty: bool
    threads: int
    rules_declared: int
    rules_added: int
    gate_a: str
    model: str | None = None
    episodes: int = -1
    gate_d: str = "gate D not requested"

    @property
    def path(self) -> Path:
        return Path(self.directory)


def prepare_run_directory(
    directory: Path,
    *,
    settings_xml: Path,
    rules_csv: Path | None = None,
    extra_config: tuple[Path, ...] = (),
    overwrite: bool = False,
) -> Path:
    """Create `<directory>` with a self-contained `config/`, and return the XML inside it.

    Every input is copied, never referenced: a run that reads a file outside its own directory is
    a run whose inputs can change under it between the launch and the reading.
    """
    if directory.exists():
        if not overwrite:
            raise RunDirectoryError(
                f"{directory} already exists. Runs are never written into an existing directory, "
                "because a leftover output/ makes a failed run look like a finished one. Pass "
                "overwrite=True only when you mean to discard what is there."
            )
        if not (directory / "config").is_dir():
            raise RunDirectoryError(
                f"refusing to delete {directory}: it has no config/, so it is not a run directory "
                "this module produced. overwrite=True discards a previous run, and must not be "
                "able to discard anything else."
            )
        shutil.rmtree(directory)

    config = directory / "config"
    config.mkdir(parents=True)
    (directory / "output").mkdir()

    if not settings_xml.is_file():
        raise RunDirectoryError(f"settings XML not found: {settings_xml}")
    target_xml = config / settings_xml.name
    shutil.copy2(settings_xml, target_xml)

    for source in extra_config:
        if not source.is_file():
            raise RunDirectoryError(f"configuration file not found: {source}")
        shutil.copy2(source, config / source.name)

    if rules_csv is not None:
        if not rules_csv.is_file():
            raise RunDirectoryError(f"rules CSV not found: {rules_csv}")
        shutil.copy2(rules_csv, config / rules_csv.name)
        _point_rules_at_local_config(target_xml, rules_csv.name)

    _point_initial_conditions_at_local_config(target_xml, config)
    return target_xml


def _block(text: str, tag: str) -> tuple[int, int] | None:
    """The span of the text between `<tag>` and `</tag>`, or None when the block is absent."""
    opening = text.find(f"<{tag}>")
    if opening < 0:
        return None
    start = opening + len(tag) + 2
    end = text.find(f"</{tag}>", start)
    return None if end < 0 else (start, end)


def _rewrite_folder_in(xml_path: Path, tag: str) -> bool:
    """Point the `<folder>` inside one block at `./config`. Returns False when there is none.

    Scoped to the block on purpose. A whole-file `<folder>` substitution is right only by accident:
    the stock `PhysiCell_settings.xml` happens to open with `<cell_rules>` at line 3, but it also
    holds `<folder>output/</folder>` in `<save>` and another `<folder>` in `<initial_conditions>`.
    Move `<cell_rules>` below `<save>` in a model's XML and a first-match rewrite silently redirects
    the output directory instead of the rules.
    """
    text = xml_path.read_text()
    span = _block(text, tag)
    if span is None:
        return False
    head, body, tail = text[: span[0]], text[span[0] : span[1]], text[span[1] :]
    rewritten, count = FOLDER.subn(rf"\1{LOCAL_CONFIG}\3", body, count=1)
    if count != 1:
        return False
    xml_path.write_text(head + rewritten + tail)
    return True


def _point_rules_at_local_config(xml_path: Path, rules_name: str) -> None:
    """Point the ruleset at `./config` so its path resolves from the run directory.

    Refuses rather than guesses when the XML names a different rules file than the one copied in:
    that disagreement is how a run loads the previous experiment's rules.
    """
    text = xml_path.read_text()
    span = _block(text, "cell_rules")
    if span is None:
        raise RunDirectoryError(
            f"{xml_path} has no <cell_rules> block, so a rules CSV cannot be attached to it. "
            "Without that block the engine prints 'Cannot parse cell rules, so disabling.' once, "
            "at startup, and then runs untreated to completion."
        )
    declared = FILENAME.search(text, span[0], span[1])
    if declared is None:
        raise RunDirectoryError(
            f"{xml_path} declares a <cell_rules> block with no <filename> in it. Name the CSV "
            "there, or the ruleset is skipped for an unknown format."
        )
    if declared.group(1).strip() != rules_name:
        raise RunDirectoryError(
            f"{xml_path} declares ruleset filename {declared.group(1).strip()!r} but the CSV "
            f"being copied in is {rules_name!r}. Equal names, or the run loads the wrong rules."
        )
    if not _rewrite_folder_in(xml_path, "cell_rules"):
        raise RunDirectoryError(
            f"{xml_path} has no <folder> inside <cell_rules> to point at {LOCAL_CONFIG}"
        )


def _point_initial_conditions_at_local_config(xml_path: Path, config: Path) -> None:
    """Point `<initial_conditions>` at `./config`, but only if the file it names was copied in.

    The condition is what keeps this from breaking a model that reads its cell positions from
    somewhere deliberate. When the named file *is* present locally, pointing at it is the whole
    contract: a run reads its inputs from its own directory and from nowhere else.
    """
    text = xml_path.read_text()
    span = _block(text, "initial_conditions")
    if span is None:
        return
    declared = FILENAME.search(text, span[0], span[1])
    if declared is None:
        return
    if (config / Path(declared.group(1).strip()).name).is_file():
        _rewrite_folder_in(xml_path, "initial_conditions")


def _set_thread_count(xml_path: Path, threads: int) -> None:
    """Write the thread count into the XML, because that is the one the engine obeys.

    `OMP_NUM_THREADS` is set as well, for any library that reads it, but the engine overrides it:
    `main.cpp:91` and `:123` call `omp_set_num_threads(PhysiCell_settings.omp_num_threads)` after
    loading the settings, once at startup and again at every episode reset. A run asked for at
    `threads=8` with `<omp_num_threads>1</omp_num_threads>` in the XML therefore ran on one thread
    and reported eight in its record — which is how an unrepeatable result gets a thread count that
    exonerates it. `threads` is part of the record, so it has to be the number that acted.
    """
    text = xml_path.read_text()
    replaced, count = re.subn(
        r"(<omp_num_threads>)[^<]*(</omp_num_threads>)",
        rf"\g<1>{threads}\g<2>",
        text,
    )
    if count == 0:
        raise RunDirectoryError(
            f"{xml_path} declares no <omp_num_threads>, so the thread count cannot be set and the "
            "engine would use its own default while the run record claims "
            f"{threads}. Add the element to the settings XML."
        )
    if count > 1:
        raise RunDirectoryError(
            f"{xml_path} declares <omp_num_threads> {count} times; which one the engine reads is "
            "not something to guess at"
        )
    if replaced != text:
        xml_path.write_text(replaced)


def run_once(
    engine: Engine,
    *,
    directory: Path,
    settings_xml: Path,
    rules_csv: Path | None = None,
    extra_config: tuple[Path, ...] = (),
    threads: int = 1,
    expect_rules: bool = True,
    timeout: float | None = None,
    overwrite: bool = False,
    binary: Path | None = None,
    model: ModelDeclaration | None = None,
) -> RunResult:
    """Prepare, execute and gate one run. Raises on a void run; the directory is kept either way.

    `binary` overrides `engine.project`, which is what lets this function be exercised end to end
    against a stand-in that prints a recorded engine log — the gate is then shown failing and
    passing with no C++ toolchain in the loop.

    `model` is the declaration this run is driving, and it does two things. It writes the model's
    name into `run.json`, so a result read next month says which model produced it instead of
    leaving that to a folder name. And it puts the episode count through gate D: a model that
    declares four episodes per call and writes one has quartered what the budget bought, which no
    other gate notices because every episode that did run is correct. The declaration's digests are
    *not* compared here. A study rewrites the settings XML on purpose — that is what a parameter
    search is — so a per-run digest would go red on every call and teach its reader to ignore it.
    The digests belong to `model.open_study`, once, on the files the study starts from.
    """
    executable = binary if binary is not None else engine.project
    if not (executable.is_file() and os.access(executable, os.X_OK)):
        raise EngineNotBuiltError(
            f"{executable} is not an executable. Switching branches changes the C++ source, so "
            "every branch switch invalidates the build: run `make` in the engine root first. A "
            "batch started after a switch without a rebuild runs the previous branch's binary."
        )
    if threads < 1:
        raise ValueError(f"threads={threads}; one thread per process, never zero")

    target_xml = prepare_run_directory(
        directory,
        settings_xml=settings_xml,
        rules_csv=rules_csv,
        extra_config=extra_config,
        overwrite=overwrite,
    )
    _set_thread_count(target_xml, threads)
    relative_xml = target_xml.relative_to(directory)
    argv = (str(executable.resolve()), str(relative_xml))

    environment = dict(os.environ, OMP_NUM_THREADS=str(threads))
    started = time.monotonic()
    try:
        done = subprocess.run(
            argv,
            cwd=directory,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        stdout, exit_code = done.stdout, done.returncode
        stderr = done.stderr
    except subprocess.TimeoutExpired as expired:
        stdout = expired.stdout or ""
        stdout = stdout.decode() if isinstance(stdout, bytes) else stdout
        (directory / STDOUT_LOG).write_text(stdout)
        raise RunFailedError(
            f"the engine did not finish within {timeout} s; its output so far is in "
            f"{directory / STDOUT_LOG}. A partial run is not a short run: nothing in "
            f"{directory / 'output'} may be read."
        ) from expired
    seconds = time.monotonic() - started

    (directory / STDOUT_LOG).write_text(stdout + ("\n--- stderr ---\n" + stderr if stderr else ""))

    csv_text = (
        (directory / "config" / rules_csv.name).read_text() if rules_csv is not None else ""
    )
    try:
        report = check_rules_loaded(
            stdout, csv_text, exit_code=exit_code, expect_rules=expect_rules
        )
    except Exception:
        _write_record(directory, engine, argv, exit_code, seconds, threads, None, model=model)
        raise

    if model is not None:
        try:
            episodes = check_episodes(directory, model)
        except Exception:
            _write_record(directory, engine, argv, exit_code, seconds, threads, report, model=model)
            raise
    else:
        episodes = -1

    return _write_record(
        directory, engine, argv, exit_code, seconds, threads, report, model=model, episodes=episodes
    )


def _write_record(
    directory: Path,
    engine: Engine,
    argv: tuple[str, ...],
    exit_code: int,
    seconds: float,
    threads: int,
    report: RulesReport | None,
    *,
    model: ModelDeclaration | None = None,
    episodes: int = -1,
) -> RunResult:
    """Write `run.json`, for a passing run and for a void one alike.

    A void run that leaves no record is a run somebody re-reads next week as if it had passed.
    """
    if model is None:
        gate_d = "gate D not requested"
    elif episodes < 0:
        gate_d = f"gate D VOID on {model.name}"
    else:
        gate_d = (
            f"gate D: {model.name} wrote {episodes} episode(s) per call, as declared "
            f"({model.engine} {model.engine_version})"
        )
    result = RunResult(
        directory=str(directory),
        argv=argv,
        exit_code=exit_code,
        seconds=round(seconds, 3),
        branch=engine.branch,
        commit=engine.commit,
        dirty=engine.dirty,
        threads=threads,
        rules_declared=report.declared if report else -1,
        rules_added=report.added if report else -1,
        gate_a=report.describe() if report else "gate A VOID",
        model=model.name if model is not None else None,
        episodes=episodes,
        gate_d=gate_d,
    )
    (directory / RUN_RECORD).write_text(json.dumps(asdict(result), indent=2) + "\n")
    return result
