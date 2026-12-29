"""The three gates of [docs/PROTOCOL.md](../../docs/PROTOCOL.md). Each is shown failing first.

| Gate | Claim | Shape |
|---|---|---|
| A | the rules loaded | text in, verdict out: the engine's stdout against the CSV's row count |
| B | the repeat is bit-identical | two output directories compared file by file |
| C | the dose arrived | an array of per-voxel densities in, verdict out |

A and C take data and return a verdict, so they are testable with no engine. B is irreducibly a
file comparison, which is why it is the only one here that opens anything.

------------------------------------------------------------------------------------------------
Gate A — the rules loaded. Text in, verdict out, no file read.

The failure this gate exists for: PhysiCell resolves the rules CSV **relative to the working
directory**, and when it cannot find it the run does not stop. It prints one warning, loads zero
rules, completes, and reports plausible numbers. The result is an untreated run wearing a treated
run's label. That has happened in the PhD work, which is why it is [LAW L2](../../LAWS.md).

The check is therefore a **count**, never "the file exists". Every marker below was read out of
`PhysiCell/core/PhysiCell_rules.cpp` at version 1.14.2, with the line it is printed from:

| Marker | Line | Means |
|---|---|---|
| `Adding rule for ` | 1752 | one accepted CSV row (v1's copy is at 1478; only v3 runs) |
| `Processing rules in file ` | 1803 | the CSV opened — its absence is the silent zero |
| `Warning: Rules file ... failed to open.` | 1799 | **the L2 failure**: wrong cwd, run continues |
| `Warning: Misformed rule` | 1721 | a row was skipped; the count will not match |
| `Skipping commented rule (` | 1789 | a `//` row, deliberate, excluded from both counts |
| `Cannot parse cell rules, so disabling.` | 1830/1841/1851 | no `<cell_rules>` block in the XML |
| `Warning: Ruleset had unknown format (` | 1935 | the ruleset was declared and then skipped |

Not covered here, deliberately: an unknown cell type, signal or behavior calls `exit(-1)` inside
`add_rule` (1892) and `add_signal` (260), so it arrives as a non-zero exit code and is caught by
the caller, not by a marker. `check_rules_loaded` takes that exit code for exactly that reason.

Why these functions take text and not paths: this is the one gate whose correctness has to be
testable without a C++ toolchain, so it is shown failing on canned logs in `tests/test_gates.py`
(a gate that has never failed has never been tested) and `run.py` does the reading.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

RULE_ADDED = "Adding rule for "
FILE_OPENED = "Processing rules in file "
FILE_NOT_OPENED = "Warning: Rules file "  # ... failed to open.  (NOT "Rules export file")
MALFORMED = "Warning: Misformed rule"
COMMENTED = "Skipping commented rule ("
RULES_DISABLED = "Cannot parse cell rules, so disabling."
UNKNOWN_FORMAT = "Warning: Ruleset had unknown format ("

V3_COLUMNS = 8


class GateFailure(RuntimeError):
    """A gate refused the run. The run is void, not merely suspect."""


class RulesNotLoadedError(GateFailure):
    """Gate A refused: the rules the configuration declares are not the rules the engine loaded."""


@dataclass(frozen=True)
class RulesReport:
    """What the two texts say, before any verdict is drawn from them."""

    declared: int
    added: int
    commented: int
    malformed_rows: tuple[int, ...] = ()
    refusals: tuple[str, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.refusals and self.declared == self.added

    def describe(self) -> str:
        """One line for the run record and for the log entry."""
        state = "ok" if self.ok else "VOID"
        return f"gate A {state}: {self.added}/{self.declared} rules loaded"


def rules_declared(csv_text: str) -> int:
    """Count the rules a v3 rules CSV declares: non-empty, non-comment rows.

    There is no header row in v3 — verified against a real file, `PhysiCell/config/cell_rules.csv`,
    whose six data rows are six rules. A header would be counted as a rule here and refused by the
    engine as a misformed row, which is the correct outcome: the two counts disagree and the gate
    says so, rather than both being wrong by one.
    """
    return sum(1 for line in _data_lines(csv_text) if not _is_comment(line))


def rules_commented(csv_text: str) -> int:
    return sum(1 for line in _data_lines(csv_text) if _is_comment(line))


def malformed_rows(csv_text: str) -> tuple[int, ...]:
    """1-based line numbers of the rows the engine will skip (its own test, lines 1709-1717).

    The engine skips these with a warning and keeps going, so without this the count mismatch is
    all that is left and it does not say which row.

    Its test is `input.size() != 8` or `input[n].empty()`, so a field holding one space is **not**
    skipped. Gate A is therefore blind to it on purpose, and the blindness is worth stating: a
    space in a text column reaches `add_rule`, which exits -1 — caught here by the exit code — but
    a space in a numeric column is read as `atof(" ") == 0`, so the rule loads, the counts match
    and the gate passes on a half-max of zero. That is a parameter defect, not a loading defect,
    and it belongs to whatever checks the parameters.
    """
    bad = []
    for number, line in enumerate(csv_text.splitlines(), start=1):
        if len(line) == 0 or _is_comment(line):
            continue
        fields = _fields(line)
        if len(fields) != V3_COLUMNS or any(f == "" for f in fields):
            bad.append(number)
    return tuple(bad)


def rules_added(stdout: str) -> int:
    """Count what the engine says it added. One line per accepted row."""
    return stdout.count(RULE_ADDED)


def read_rules_log(stdout: str, csv_text: str) -> RulesReport:
    """Compare the engine's own output against the CSV that was written. No verdict, no raise."""
    declared = rules_declared(csv_text)
    refusals: list[str] = []

    if RULES_DISABLED in stdout:
        refusals.append(
            "the engine found no <cell_rules>/<rulesets>/<ruleset> in the XML and disabled rules "
            "entirely, so this run is untreated whatever its numbers look like"
        )
    if FILE_NOT_OPENED in stdout and "failed to open" in stdout:
        refusals.append(
            "the engine could not open the rules CSV and continued anyway — this is the L2 "
            "failure: check the working directory the engine ran in against the <folder> the XML "
            "declares, because <folder> is resolved relative to the cwd"
        )
    if UNKNOWN_FORMAT in stdout:
        refusals.append("the ruleset was declared and then skipped for an unknown format")
    if MALFORMED in stdout:
        refusals.append("the engine skipped at least one row as misformed")
    if declared > 0 and FILE_OPENED not in stdout:
        refusals.append(
            f"the CSV declares {declared} rules and the engine never reported opening a rules "
            "file at all — a ruleset with enabled=\"false\" leaves no other trace"
        )

    return RulesReport(
        declared=declared,
        added=rules_added(stdout),
        commented=rules_commented(csv_text),
        malformed_rows=malformed_rows(csv_text),
        refusals=tuple(refusals),
    )


def check_rules_loaded(
    stdout: str,
    csv_text: str,
    *,
    exit_code: int = 0,
    expect_rules: bool = True,
) -> RulesReport:
    """Gate A. Returns the report when the run is readable, raises when it is void.

    `exit_code` is part of the gate because the engine's loudest rule failures — an unknown cell
    type, signal or behavior — call `exit(-1)` and leave a *matching* count behind them: the
    "Adding rule for" line is printed before `add_rule` is called.

    `expect_rules=False` is how an untreated control states its intent. It is not a way to pass the
    gate: zero declared and zero added then passes, and **any** rule that loaded refuses, because a
    control that quietly received the treatment is the same failure read from the other side.
    """
    report = read_rules_log(stdout, csv_text)
    problems = list(report.refusals)

    if exit_code != 0:
        problems.insert(
            0,
            f"the engine exited {exit_code}; an unknown cell type, signal or behavior exits -1 "
            'from inside add_rule, after its "Adding rule for" line was already printed, so a '
            "matching count here proves nothing",
        )
    if report.declared != report.added:
        problems.append(
            f"the CSV declares {report.declared} rules and the engine added {report.added}"
            + (
                f"; rows not of {V3_COLUMNS} fields: {list(report.malformed_rows)}"
                if report.malformed_rows
                else ""
            )
        )
    if expect_rules and report.declared == 0:
        problems.append(
            "no rules were declared, and this run expects rules; a gate that passes on zero is a "
            "decoration. Pass expect_rules=False if the arm is deliberately untreated."
        )
    if not expect_rules and report.added:
        problems.append(
            f"this run declared itself untreated and the engine added {report.added} rules; the "
            "control received the treatment"
        )

    if problems:
        raise RulesNotLoadedError(
            "gate A refused this run (LAW L2 — a run whose rules did not load is an untreated "
            "run):\n  - " + "\n  - ".join(problems)
        )
    return report


def _data_lines(csv_text: str) -> list[str]:
    """The lines the engine hands to its row parser: every line of non-zero length (line 1809).

    Not `.strip()`-filtered, because the engine's test is `line.size() > 0`. A line holding one
    space is therefore a declared row that the engine will refuse as misformed, and reporting the
    resulting mismatch is the point — silently dropping it here would hide a real defect in a file.
    """
    return [line for line in csv_text.splitlines() if len(line) > 0]


def _fields(line: str) -> list[str]:
    """Split a row the way the engine does (line 1780): commas, then tab if that is not 8 fields.

    The tab fallback is real and easy to miss — a tab-separated file with eight columns loads
    correctly, so counting it as malformed here would refuse a run the engine accepted.
    """
    fields = line.split(",")
    if len(fields) != V3_COLUMNS:
        fields = line.split("\t")
    return fields


def _is_comment(line: str) -> bool:
    """A row whose **first field** begins with `//` (line 1788).

    Tested on the unstripped field, as the engine tests it: `  //x` has a first field of `  //x`,
    which does not begin with `/`, so the engine calls it a misformed rule rather than a comment.
    Stripping here would hide that disagreement instead of reporting it.
    """
    first = _fields(line)[0]
    return first[:2] == "//"


# ------------------------------------------------------------------------------------------------
# Gate B — the repeat is bit-identical.
#
# The failure this gate exists for: a result that cannot be reproduced on the same machine, from
# the same configuration and the same seed, is not a result. The usual cause is not a bug in the
# model but a setting that was believed not to matter — the number of OpenMP threads being the
# first suspect, since the mechanics and diffusion loops reduce over cells in thread order.
#
# What had to be measured before this could be written, because a naive byte comparison refuses
# every honest repeat: two runs of the same pinned seed (`<random_seed>5</random_seed>`, one
# thread, PhysiCell 1.14.2) wrote 220 files each, identical file lists, **164 byte-identical and
# 56 differing**. Every differing file was an `.xml` (28) or an `.svg` (28); every `.mat`, `.txt`
# and `.csv` was byte-identical. Diffing the 56 showed:
#
#   * the XML differs **only** in `<current_runtime>`, `<created>` and `<last_modified>` — and the
#     first of those carries an attribute, `<current_runtime units="sec">0.324645</current_runtime>`
#     at line 30, so a regex closing the tag right after the name silently matches nothing;
#   * the SVG differs **only** on one line, the wall-clock runtime footer.
#
# So the model output is already bit-identical and the 56 differences are provenance. They are
# removed here, and nothing else is: a difference this module does not know about is reported,
# never normalised away.
#
# The one trap in the SVG: it holds **two** time strings. Line 16 is simulated time
# (`Current time: 0 days, 1 hours, and 0.02 minutes, z = 0.00 µm`) and is deterministic — stripping
# it would make a run of the wrong duration compare equal. Line 1220 is the wall-clock footer
# (`   0 days, 0 hours, 0 minutes, and 0.7190 seconds`). `SVG_RUNTIME` is anchored to a whole line
# and requires the `minutes, and <number> seconds` tail, which the simulated line does not have.
# ------------------------------------------------------------------------------------------------

PROVENANCE_ELEMENTS = ("current_runtime", "created", "last_modified")
SVG_RUNTIME = re.compile(
    r"^\s*\d+ days, \d+ hours, \d+ minutes, and [\d.]+ seconds\s*$",
    re.MULTILINE,
)
CANONICALISED_SUFFIXES = (".xml", ".svg")
DIGEST_CHUNK = 1 << 20


class RepeatNotIdenticalError(GateFailure):
    """Gate B refused: the same configuration and seed did not produce the same output twice."""


@dataclass(frozen=True)
class RepeatReport:
    """What the two directories hold, before any verdict is drawn from them."""

    compared: int
    identical: tuple[str, ...] = ()
    differing: tuple[str, ...] = ()
    provenance_only: tuple[str, ...] = ()
    only_in_first: tuple[str, ...] = ()
    only_in_second: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return (
            self.compared > 0
            and not self.differing
            and not self.only_in_first
            and not self.only_in_second
        )

    def describe(self) -> str:
        """One line for the run record and for the log entry."""
        state = "ok" if self.ok else "VOID"
        return (
            f"gate B {state}: {len(self.identical)}/{self.compared} files identical, "
            f"{len(self.provenance_only)} provenance-only, {len(self.differing)} differing"
        )


def canonical_bytes(path: Path) -> bytes:
    """The file's bytes with the provenance this module has measured removed, and nothing else.

    Only `.xml` and `.svg` are touched, because those are the only two kinds that were measured to
    differ between two runs of one seed. A file of any other suffix is returned verbatim, so a new
    output format starts out strict and is noticed rather than excused.
    """
    raw = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix not in CANONICALISED_SUFFIXES:
        return raw
    text = raw.decode("utf-8", errors="surrogateescape")
    if suffix == ".xml":
        for element in PROVENANCE_ELEMENTS:
            text = re.sub(
                rf"<{element}\b[^>]*>.*?</{element}>",
                f"<{element}/>",
                text,
                flags=re.DOTALL,
            )
    else:
        text = SVG_RUNTIME.sub("", text)
    return text.encode("utf-8", errors="surrogateescape")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(DIGEST_CHUNK), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _relative_files(directory: Path) -> dict[str, Path]:
    return {
        str(path.relative_to(directory)): path
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def compare_run_outputs(first: Path, second: Path) -> RepeatReport:
    """Compare two output trees file by file. No verdict, no raise.

    A file is `identical` when its raw bytes match, `provenance_only` when only the canonical bytes
    match, and `differing` otherwise. The three sets are disjoint and the raw digest is taken
    first, so a run that happens to be byte-perfect is reported as byte-perfect rather than as
    "equal after normalisation".
    """
    left = _relative_files(Path(first))
    right = _relative_files(Path(second))
    shared = sorted(set(left) & set(right))

    identical: list[str] = []
    provenance_only: list[str] = []
    differing: list[str] = []
    for name in shared:
        if _file_digest(left[name]) == _file_digest(right[name]):
            identical.append(name)
        elif _digest(canonical_bytes(left[name])) == _digest(canonical_bytes(right[name])):
            provenance_only.append(name)
        else:
            differing.append(name)

    return RepeatReport(
        compared=len(shared),
        identical=tuple(identical),
        differing=tuple(differing),
        provenance_only=tuple(provenance_only),
        only_in_first=tuple(sorted(set(left) - set(right))),
        only_in_second=tuple(sorted(set(right) - set(left))),
    )


def check_repeat_is_identical(first: Path, second: Path) -> RepeatReport:
    """Gate B. Returns the report when the repeat holds, raises when it does not.

    An empty comparison refuses: two directories with no file in common agree on nothing, and a
    gate that passes on nothing is a decoration.
    """
    report = compare_run_outputs(first, second)
    problems: list[str] = []

    if report.compared == 0:
        problems.append(
            f"the two directories have no file in common ({first} and {second}); either the runs "
            "wrote nowhere or the comparison was pointed at the wrong level"
        )
    if report.only_in_first:
        problems.append(f"only in the first run: {_few(report.only_in_first)}")
    if report.only_in_second:
        problems.append(f"only in the second run: {_few(report.only_in_second)}")
    if report.differing:
        problems.append(
            f"{len(report.differing)} files differ beyond provenance: {_few(report.differing)}; "
            "the same configuration and seed did not produce the same output twice, so compare "
            "the thread count, the OpenMP schedule and the seed before reading any number from "
            "either run"
        )

    if problems:
        raise RepeatNotIdenticalError(
            "gate B refused this pair of runs (a result that does not repeat is not a result):"
            "\n  - " + "\n  - ".join(problems)
        )
    return report


def _few(names: Sequence[str], limit: int = 5) -> str:
    shown = ", ".join(names[:limit])
    return shown if len(names) <= limit else f"{shown}, ... (+{len(names) - limit})"


# ------------------------------------------------------------------------------------------------
# Gate C — the dose arrived.
#
# The failure this gate exists for: the action a controller commanded and the density a cell was
# exposed to are two different numbers, and only the second one acts on the model. The commanded
# dose is written by the code under test, so reading it back proves nothing.
#
# This model's parameters make the failure concrete rather than hypothetical. `drug_1` has
# `diffusion_coefficient = 0` and its Dirichlet condition is disabled, so nothing moves and nothing
# enters at the wall: direct voxel injection is the only route in. The bare engine with no control
# loop therefore writes `drug_1` identically zero in all 3969 voxels — measured on
# `output00000003_microenvironment0.mat`, whose single matrix is (4 + 5, 3969).
#
# The verdict is pure: the per-voxel array goes in, a verdict comes out. Reading the `.mat` is
# `results/microenvironment.py`, which returns data and never a verdict.
# ------------------------------------------------------------------------------------------------


class DoseDidNotArriveError(GateFailure):
    """Gate C refused: the substrate field does not show the dose the run claims to have given."""


@dataclass(frozen=True)
class DoseReport:
    """What the field holds, before any verdict is drawn from it."""

    substrate: str
    voxels: int
    reached: int
    peak: float
    mean: float
    region_voxels: int | None = None
    region_reached: int | None = None
    region_peak: float | None = None
    outside_peak: float | None = None
    refusals: tuple[str, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.refusals

    def describe(self) -> str:
        """One line for the run record and for the log entry."""
        state = "ok" if self.ok else "VOID"
        where = "" if self.region_voxels is None else f" ({self.region_reached} in region)"
        return (
            f"gate C {state}: {self.substrate} reached {self.reached}/{self.voxels} voxels"
            f"{where}, peak {self.peak:.4g}"
        )


def read_dose(
    values: np.ndarray,
    *,
    substrate: str,
    region: np.ndarray | None = None,
    threshold: float = 0.0,
) -> DoseReport:
    """Measure a substrate field. No verdict, no raise.

    `values` is one density per voxel, as `results.Frame.of(substrate)` returns it. `region` is a
    boolean mask over the same voxels — typically `Frame.within(radius)` — and when it is given the
    peak outside it is measured too, which is what separates "nothing arrived" from "it arrived
    somewhere else".

    `threshold` is a density, exclusive: a voxel counts as reached at `> threshold`. The default of
    0.0 means strictly positive, which is the right test for a substrate whose initial condition is
    0 and whose only source is injection.
    """
    flat = np.asarray(values, dtype=float).ravel()
    if flat.size == 0:
        return DoseReport(
            substrate=substrate,
            voxels=0,
            reached=0,
            peak=float("nan"),
            mean=float("nan"),
            refusals=("the field is empty: no voxel was read",),
        )

    above = flat > threshold
    report = DoseReport(
        substrate=substrate,
        voxels=int(flat.size),
        reached=int(above.sum()),
        peak=float(flat.max()),
        mean=float(flat.mean()),
    )
    if region is None:
        return report

    mask = np.asarray(region, dtype=bool).ravel()
    if mask.size != flat.size:
        return replace(
            report,
            refusals=(
                f"the region mask covers {mask.size} voxels and the field {flat.size}; they are "
                "not the same mesh",
            ),
        )
    inside = flat[mask]
    outside = flat[~mask]
    return replace(
        report,
        region_voxels=int(mask.sum()),
        region_reached=int((inside > threshold).sum()),
        region_peak=float(inside.max()) if inside.size else float("nan"),
        outside_peak=float(outside.max()) if outside.size else float("nan"),
    )


def check_dose_arrived(
    values: np.ndarray,
    *,
    substrate: str,
    expect_dose: bool = True,
    region: np.ndarray | None = None,
    threshold: float = 0.0,
) -> DoseReport:
    """Gate C. Returns the report when the field matches the run's claim, raises when it does not.

    `expect_dose=False` is how an untreated arm states its intent, and it is not a way to pass: a
    control whose field shows the drug refuses, because a control that was quietly dosed is the
    same failure read from the other side.
    """
    report = read_dose(values, substrate=substrate, region=region, threshold=threshold)
    problems = list(report.refusals)

    if expect_dose and report.reached == 0 and report.voxels:
        problems.append(
            f"{substrate} is at or below {threshold} in all {report.voxels} voxels, peak "
            f"{report.peak:.4g}: the dose this run commanded never reached the field. Check that "
            "the control loop writes into the microenvironment and not only into its own action "
            "record, and that the substrate's diffusion coefficient and Dirichlet condition allow "
            "it to arrive where it is being read"
        )
    if (
        expect_dose
        and report.region_reached == 0
        and report.reached
        and report.outside_peak is not None
    ):
        problems.append(
            f"{substrate} reached {report.reached} voxels but none inside the region asked for; "
            f"the peak outside it is {report.outside_peak:.4g}. The dose arrived somewhere else "
            "than where it was aimed"
        )
    if not expect_dose and report.reached:
        problems.append(
            f"this run declared itself undosed and {substrate} is above {threshold} in "
            f"{report.reached} voxels, peak {report.peak:.4g}; the control received the drug"
        )

    if problems:
        raise DoseDidNotArriveError(
            "gate C refused this run (the commanded dose is written by the code under test; only "
            "the field acts on the model):\n  - " + "\n  - ".join(problems)
        )
    return report
