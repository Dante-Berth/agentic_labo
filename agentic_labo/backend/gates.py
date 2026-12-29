"""Gate A — the rules loaded. Text in, verdict out, no file read.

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

from dataclasses import dataclass, field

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
