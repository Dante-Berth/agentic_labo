"""The experiment harness: what every study does before, around and after its engine calls.

Impure, like `backend/` and `results/`, because it starts the engine and writes files.

**Why this module exists, measured rather than argued.** Three scripts in one experiment folder,
written within three days, already disagreed about the same hazards: one refused a dirty engine
checkout and two printed the flag and ran anyway; one refused to overwrite its own output file and
two did not; three spellings of the cost record; and one of the three re-implemented the settings
writer rather than calling it. Each disagreement is a place where a number can be produced under a
condition the repository says it forbids.

Prose did not prevent any of it. `PREREG.md` carries a `**Kill.**` heading whose own text requires a
reachable threshold, and three registrations in a row drafted one that could not fire. A heading
filled in correctly still lies; a function that refuses does not. So the rules that can be moved
into a signature are moved here, and the experiment keeps only what is genuinely its own: what a
biopsy is, which channels it reads, and what counts as a good fit.

The division of labour is deliberate: this module owns **provenance** (which engine, which model,
which seeds, which file) and the **mechanics of one batch**. It owns no objective and no verdict.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from agentic_labo.backend.batch import RunSpec, run_batch
from agentic_labo.backend.gates import (
    DoseReport,
    RepeatReport,
    check_dose_arrived,
    check_repeat_is_identical,
)
from agentic_labo.backend.model import (
    DeclarationReport,
    ModelDeclaration,
    open_study,
    resolve_files,
    resolve_variants,
)
from agentic_labo.config import Engine, engine
from agentic_labo.explore.space import Space, relative_error
from agentic_labo.results.microenvironment import (
    Frame,
    microenvironment_frames,
    read_microenvironment,
    substrate_names,
)

REPO = Path(__file__).resolve().parents[1]

# ``## R4 — <title> (registered <date>, status: open)``; the status runs to the end of the line.
REGISTRATION = re.compile(
    r"^##\s+(R\d+)\s+—\s+(.*?)\s*\(registered\s+([^,]+),\s*status:\s*(.*)\)\s*$"
)


class StudyRefused(RuntimeError):
    """A study was asked to spend engine time under a condition the repository does not allow."""


@dataclass(frozen=True)
class Study:
    """One registered study, opened: its engine, its model, and the files gate D confronted.

    `files` is the only way to the configuration, which is the point. A study that obtained those
    three paths some other way could drive the engine checkout while gate D certified an owned
    copy in `models/<name>/files` — a green gate over the wrong bytes, which is the single failure
    gate D exists to make impossible, and which happened.
    """

    registration: str
    engine: Engine
    declaration: ModelDeclaration
    report: DeclarationReport
    files: tuple[Path, Path, Path]
    work: Path
    record: Path
    out: Path
    keep: bool
    variants: tuple[Path, ...] = ()
    started: float = field(default_factory=time.monotonic)

    @property
    def settings_xml(self) -> Path:
        """The stock settings file: read, never written. Each call writes its own copy."""
        return self.files[0]

    @property
    def config(self) -> tuple[Path, ...]:
        """Every data file the model declares, which is what travels to a run's `config/`.

        The reference `cells` file **and** every arm of `[files.variants]`, because which arm the
        engine opens is named inside the settings XML. A run that shipped only the arm its settings
        name would be a run whose configuration cannot be compared to its neighbour's; a run that
        shipped only the reference would silently have no file to open at all.
        """
        return (self.files[2], *self.variants)


@dataclass(frozen=True)
class Evaluation:
    """One engine call's fate and what was read from it. A refused call carries `value=None`."""

    name: str
    point: np.ndarray
    seed: int | None
    settings_xml: Path
    seconds: float
    ok: bool
    gate_d: str | None
    value: object | None
    unreadable: str | None = None

    def as_dict(self, *, names: tuple[str, ...]) -> dict:
        """The row a result file keeps. `names` comes from the space, so a column cannot drift."""
        return {
            "name": self.name,
            **dict(zip(names, (float(v) for v in self.point), strict=True)),
            "seed": self.seed,
            "seconds": self.seconds,
            "ok": self.ok,
            "gate_d": self.gate_d,
            "unreadable": self.unreadable,
        }


def open_experiment(
    registration: str,
    *,
    model: str,
    work: Path,
    out: Path,
    models_root: Path | None = None,
    prereg: Path | None = None,
    allow_dirty: bool = False,
    overwrite: bool = False,
    keep: bool = False,
    verbose: bool = True,
) -> Study:
    """Every refusal a study owes, in one call, before one second of engine time is spent.

    In order: the registration names an **open** section of `PREREG.md`; the engine is built; the
    checkout is clean, or `allow_dirty` says so out loud; the output file does not already exist;
    and gate D confronts the declared digests against the files on disk. Only then are the paths
    the gate blessed handed back, inside `Study`.

    Raises `StudyRefused` rather than printing and continuing. Printing the problem and running
    anyway records the problem without acting on it, which is what two of the three scripts this
    module replaces did with a dirty checkout.
    """
    found = engine()
    status = registration_status(registration, prereg=prereg)
    if status is None:
        raise StudyRefused(
            f"{registration} is not a section of {prereg or REPO / 'PREREG.md'}. A study is "
            "registered before it runs, so the section exists before the first engine call."
        )
    if status.startswith("closed") or status.startswith("killed"):
        raise StudyRefused(
            f"{registration} is registered with status {status!r}. Re-running a closed "
            "registration writes a second set of numbers under one name; register the follow-up."
        )
    if not found.is_built:
        raise StudyRefused(f"{found.project} is not built; run make in {found.root}")
    if found.dirty and not allow_dirty:
        raise StudyRefused(
            f"{found.root} has uncommitted changes; the commit {found.commit[:8]} recorded in "
            "every result file would name bytes that are not the ones built. Commit them, or "
            "pass allow_dirty."
        )
    out = Path(out)
    if out.exists() and not overwrite:
        raise StudyRefused(
            f"{out} already exists. A finished study's numbers are committed; overwriting them "
            "leaves no way to tell which run produced which number. Give another path."
        )

    declaration, report = open_study(
        model, engine=found, models_root=models_root or REPO / "models"
    )
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    study = Study(
        registration=registration,
        engine=found,
        declaration=declaration,
        report=report,
        files=resolve_files(declaration, engine_root=found.root),
        variants=tuple(resolve_variants(declaration, engine_root=found.root).values()),
        work=work,
        record=work / "record",
        out=out,
        keep=keep,
    )
    if verbose:
        print(f"engine {found.branch}@{found.commit[:8]} dirty={found.dirty}", flush=True)
        print(
            f"gate D: {declaration.describe()}, {declaration.episodes_per_call} episode(s) per "
            f"call, {len(report.found_digests)} digest(s) confronted, "
            f"{report.found_rule_count} rule(s) declared and found",
            flush=True,
        )
        print(f"{registration} is open; files: {study.settings_xml.parent}", flush=True)
    return study


def registration_status(registration: str, *, prereg: Path | None = None) -> str | None:
    """The `status:` of one `## R<n>` section, or None if the registration is not written down."""
    path = Path(prereg) if prereg else REPO / "PREREG.md"
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        found = REGISTRATION.match(line)
        if found and found.group(1) == registration:
            return found.group(4).replace("**", "").strip()
    return None


def seeds_for(registration: str, *, replicate: int, method: str) -> tuple[int, int]:
    """`(noise_seed, search_seed)`, derived so two methods cannot share a search stream.

    **The noise seed deliberately ignores `method`, and the search seed deliberately does not.**
    That asymmetry is the whole design: the two methods must face the *same* noisy observation,
    which is what makes the comparison paired, and must not face the same proposals.

    Measured 2026-12-31: three studies passed `default_rng(SEARCH_SEED + replicate)` to both
    methods, so the evolution strategy's first generation *was* the random search's first batch —
    6 of 40 points identical in every replicate of R1, R2 and R3. The defect is one argument on
    one line and no heading in a template would have seen it. Here it is unreachable.
    """
    noise = _stream(f"{registration}/replicate{replicate}/noise")
    search = _stream(f"{registration}/replicate{replicate}/{method}/search")
    return noise, search


def _stream(label: str) -> int:
    """A reproducible 32-bit seed from a label. Hashed, not added, so labels cannot collide."""
    digest = hashlib.blake2b(label.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big")


def zero_cost_baselines(space: Space, truth: np.ndarray) -> dict:
    """Every baseline that spends no engine call, scored whether or not a registration asked.

    Today that is one: "return the middle of the prior". It is here because it beat every method
    of three studies on one parameter, and because no one thought to score it until two studies
    had closed. A baseline nobody remembers to register is exactly the baseline a harness owes.
    """
    centre = space.centre()
    return {
        "prior_centre": {
            "point": centre.tolist(),
            "relative_error": relative_error(centre, np.asarray(truth, float)).tolist(),
        }
    }


STAMPED = (
    "registered",
    "engine",
    "model",
    "space",
    "baselines",
    "gates",
    "wall_seconds",
)


def write_record(
    study: Study,
    payload: dict,
    *,
    space: Space | None = None,
    truth: np.ndarray | None = None,
    confirmation: Confirmation | None = None,
) -> Path:
    """Write the result file with the provenance stamped, and refuse a payload that overrides it.

    Stamped: the registration, the engine's branch, commit and dirty flag, the model block with its
    digests and gate D's verdict, the space **including each parameter's `log` flag**, the
    zero-cost baselines, and the wall time since the study opened. The study supplies the
    measurement; it does not get to supply its own provenance, because a study that can write its
    own `model` block can write a green one.

    There is no optional output path. A probe whose `--out` defaulted to `None` closed a research
    direction and left no machine-readable record of the numbers that closed it; its table survives
    only as prose retyped into a log, which is the one thing the repository claims it never does.
    """
    clashing = sorted(set(payload) & set(STAMPED))
    if clashing:
        raise StudyRefused(
            f"the payload carries {clashing}, which the harness stamps itself. A study that "
            "writes its own provenance can write a green gate over a red run."
        )
    if space is None and truth is not None:
        raise StudyRefused("a truth was given with no space, so no baseline can be scored")

    declaration, report = study.declaration, study.report
    record = {
        "registered": study.registration,
        "engine": {
            "branch": study.engine.branch,
            "commit": study.engine.commit,
            "dirty": study.engine.dirty,
        },
        "model": {
            "name": declaration.name,
            "engine": declaration.engine,
            "engine_version": declaration.engine_version,
            "episodes_per_call": declaration.episodes_per_call,
            "borrowed_from": declaration.files_root if declaration.borrowed else None,
            "digests": report.found_digests,
            "gate_d_ok": report.ok,
        },
        **payload,
        # Gates B and C, or the statement that they were not requested. Written either way, and
        # from the harness rather than from the study, for the reason gate D is: a block that is
        # absent when the gate did not run reads exactly like a block nobody thought to add.
        "gates": (
            {"requested": False, "why": "the study did not call confirm_gates"}
            if confirmation is None
            else {"requested": True, **confirmation.as_dict()}
        ),
        "wall_seconds": time.monotonic() - study.started,
    }
    if space is not None:
        record["space"] = {
            "names": list(space.names),
            "low": space.low.tolist(),
            "high": space.high.tolist(),
            # The `log` flag, which three result files omitted. Without it a reader recomputing
            # the prior's centre has to guess the geometry from the parameter's name.
            "log": [parameter.log for parameter in space.parameters],
        }
    if truth is not None:
        record["baselines"] = zero_cost_baselines(space, truth)
    study.out.parent.mkdir(parents=True, exist_ok=True)
    study.out.write_text(json.dumps(record, indent=2))
    return study.out


def drop_frames(directory: Path) -> None:
    """Drop one run's frames, keep its record. Gate A's verdict is in `run.json`, not the matrices.

    One call of the twin study writes up to 55 MB of cell matrices to produce twelve numbers; its
    400 calls would be 22 GB. `Study.keep` turns the deletion off for one run that is looked at.
    """
    shutil.rmtree(Path(directory) / "output", ignore_errors=True)


def evaluate(
    study: Study,
    points: np.ndarray,
    *,
    tag: str,
    write_settings: Callable[[Path, Path, np.ndarray, int | None], Path],
    read: Callable[[Path, Path], object],
    workers: int = 1,
    timeout: float | None = None,
    seeds: np.ndarray | None = None,
    offset: int = 0,
) -> list[Evaluation]:
    """One batch: write a settings file per point, run it under gate D, read it, drop the frames.

    `write_settings(stock, destination, point, seed)` and `read(run_directory, settings_xml)` are
    the only two things that differ between the studies this replaces, so they are the only two
    arguments that are functions. Everything else — the declaration travelling to every `RunSpec`,
    the single cost record, the unreadable-run branch, the pruning — happens the same way for
    every study, which is why it happens here and not in the study.

    A run that finished and cannot be read is reported, not raised: a batch reports, and one
    unreadable frame must not discard the other five of its batch.
    """
    points = np.atleast_2d(np.asarray(points, float))
    if seeds is not None and len(seeds) != len(points):
        raise StudyRefused(f"{len(seeds)} seeds for {len(points)} points")
    _, rules_csv, _ = study.files

    specs, prepared = [], []
    for index, point in enumerate(points):
        name = f"{tag}_{offset + index:03d}"
        seed = None if seeds is None else int(seeds[index])
        written = write_settings(
            study.settings_xml, study.work / "inputs" / f"{name}.xml", point, seed
        )
        specs.append(
            RunSpec(
                name=name,
                directory=study.work / "runs" / name,
                settings_xml=written,
                rules_csv=rules_csv,
                extra_config=study.config,
                # Not a default. `RunSpec.model` is optional, and taking that default is how 800
                # engine calls recorded "gate D not requested" while three documents said the
                # opposite. Here the declaration cannot be left out: it comes from the Study.
                model=study.declaration,
            )
        )
        prepared.append((name, written, point, seed))

    report = run_batch(study.engine, specs, workers=workers, timeout=timeout, record=study.record)
    out = []
    for entry, (name, written, point, seed) in zip(report.entries, prepared, strict=True):
        value, unreadable = None, None
        if entry.ok:
            try:
                value = read(Path(entry.result.directory), written)
            except Exception as failure:  # a run that finished and cannot be read
                unreadable = str(failure)
                print(f"  {name}: unreadable ({unreadable})", flush=True)
        out.append(
            Evaluation(
                name=name,
                point=point,
                seed=seed,
                settings_xml=written,
                seconds=entry.seconds,
                ok=entry.ok,
                gate_d=entry.result.gate_d if entry.ok and entry.result else None,
                value=value,
                unreadable=unreadable,
            )
        )
    if not study.keep:
        for spec in specs:
            drop_frames(spec.directory)
    return out


THREADS = re.compile(r"<omp_num_threads>\s*(\d+)\s*</omp_num_threads>")


@dataclass(frozen=True)
class Confirmation:
    """What gates B and C said about one point, before any number is read from the study."""

    repeat: RepeatReport | None
    dose: DoseReport | None
    seconds: float
    directories: tuple[Path, Path] | None = None

    def as_dict(self) -> dict:
        """The block that goes into the result record, so the verdict outlives the run tree."""
        return {
            "repeat": None
            if self.repeat is None
            else {
                "compared": self.repeat.compared,
                "identical": len(self.repeat.identical),
                "provenance_only": len(self.repeat.provenance_only),
                "differing": len(self.repeat.differing),
            },
            "dose": None
            if self.dose is None
            else {
                "substrate": self.dose.substrate,
                "voxels": self.dose.voxels,
                "reached": self.dose.reached,
                "peak": self.dose.peak,
                "mean": self.dose.mean,
                "region_reached": self.dose.region_reached,
                "outside_peak": self.dose.outside_peak,
            },
            "seconds": self.seconds,
        }


def resolve_region(
    region: np.ndarray | Callable[[Frame], np.ndarray] | None, frame: Frame
) -> np.ndarray | None:
    """A region given as a function of the frame: the voxel order is known only after the run.

    A static mask cannot be written before the engine has produced the mesh; a band of the domain
    (where the T cells start, say) can, as `lambda f: f.within(100) & ~f.within(70)`. The mask is
    checked against the frame so a function that returns the wrong shape is refused here, with the
    voxel counts, rather than broadcast silently.
    """
    if region is None or not callable(region):
        return region
    mask = np.asarray(region(frame), dtype=bool)
    if mask.shape != frame.volume.shape:
        raise StudyRefused(
            f"the region function returned {mask.shape[0] if mask.ndim else 0} voxels for a frame "
            f"of {frame.volume.shape[0]}; it must return one boolean per voxel of the frame"
        )
    return mask


def confirm_gates(
    study: Study,
    point: np.ndarray,
    *,
    write_settings: Callable[[Path, Path, np.ndarray, int | None], Path],
    seed: int | None = None,
    substrate: str | None = None,
    expect_dose: bool = True,
    region: np.ndarray | Callable[[Frame], np.ndarray] | None = None,
    threshold: float = 0.0,
    repeat: bool = True,
    timeout: float | None = None,
) -> Confirmation:
    """Run one point twice and put gates B and C on the result, before the study's batch.

    Gate A fires inside every call and gate D inside every `RunSpec`, so those two cost nothing to
    keep. Gates B and C cost engine calls, which is why they are a separate step a study opens
    with rather than a per-call check: two calls once, not two per point.

    - **Gate B** compares the two output trees byte for byte. It is the only test that the
      configuration the study believes it is running is the whole configuration: a difference here
      means a number read from either run is a number read from an unknown model.
    - **Gate C** measures the substrate field of the first run. `expect_dose=False` is how an
      untreated arm states its intent, and it refuses a control that shows the drug.

    Raises `StudyRefused` when the settings declare more than one OpenMP thread, because above one
    thread multi-cell-per-voxel secretion is order dependent and the comparison would fail for a
    reason that is not the model's. `repeat=False` keeps gate C alone, for a study whose settings
    cannot be brought down to one thread.
    """
    point = np.asarray(point, float).ravel()
    # One basename, two directories. The engine copies the settings file into every episode
    # directory under its own basename, so a pair written as `confirm_a.xml` and `confirm_b.xml`
    # makes gate B report four files present on one side only -- a difference in the comparison's
    # own file names, not in the model. Measured on R6: with the names equalised the same pair is
    # identical everywhere but the two SVG clock footers, which `canonical_bytes` already excuses.
    first = write_settings(
        study.settings_xml, study.work / "inputs" / "confirm_a" / "settings.xml", point, seed
    )
    text = first.read_text(encoding="utf-8")

    if repeat:
        declared = THREADS.search(text)
        if declared and int(declared.group(1)) != 1:
            raise StudyRefused(
                f"gate B was asked for and {first} declares {declared.group(1)} OpenMP threads. "
                "Bit-identity holds at one thread only, upstream included; write the confirmation "
                "settings with one thread, or pass repeat=False and say so in the record."
            )

    _, rules_csv, _ = study.files
    names = ("confirm_a", "confirm_b") if repeat else ("confirm_a",)
    written = {"confirm_a": first}
    if repeat:
        written["confirm_b"] = write_settings(
            study.settings_xml, study.work / "inputs" / "confirm_b" / "settings.xml", point, seed
        )

    specs = [
        RunSpec(
            name=name,
            directory=study.work / "runs" / name,
            settings_xml=written[name],
            rules_csv=rules_csv,
            extra_config=study.config,
            model=study.declaration,
        )
        for name in names
    ]
    # One process at a time: the two calls are a comparison, not a throughput problem, and sharing
    # the cores would make a timing difference into a candidate explanation for a byte difference.
    report = run_batch(study.engine, specs, workers=1, timeout=timeout, record=study.record)
    seconds = sum(entry.seconds for entry in report.entries)

    failed = [entry.name for entry in report.entries if not entry.ok]
    if failed:
        raise StudyRefused(
            f"the confirmation calls did not finish ({', '.join(failed)}); gates B and C have "
            "nothing to read, so the study stops here rather than reporting them as not requested"
        )

    repeat_report = None
    if repeat:
        repeat_report = check_repeat_is_identical(
            specs[0].directory / "output", specs[1].directory / "output"
        )

    dose_report = None
    if substrate is not None:
        frames = microenvironment_frames(specs[0].directory / "output")
        if not frames:
            raise StudyRefused(
                f"gate C was asked for {substrate} and the run wrote no microenvironment frame; "
                "check that the settings save the microenvironment at all"
            )
        frame = read_microenvironment(frames[-1], names=substrate_names(text))
        dose_report = check_dose_arrived(
            frame.of(substrate),
            substrate=substrate,
            expect_dose=expect_dose,
            region=resolve_region(region, frame),
            threshold=threshold,
        )

    directories = tuple(spec.directory for spec in specs) if study.keep else None
    if not study.keep:
        for spec in specs:
            drop_frames(spec.directory)
    return Confirmation(
        repeat=repeat_report,
        dose=dose_report,
        seconds=seconds,
        directories=directories,  # type: ignore[arg-type]
    )
