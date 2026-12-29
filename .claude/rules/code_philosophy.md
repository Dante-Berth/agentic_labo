# Code philosophy — always applies

Engineering standard for this repository. Every coding task adheres to it. Adapted from
`herc_llm/.claude/rules/`, with the parts that were about markets replaced by the parts that are
about simulators.

## 1. Stack

- **Python**, managed with **uv**. Every script runs via `uv run`.
- `domain/`, `summaries/` and the planned `explore/` depend on **`numpy` and `scipy` only**. No matplotlib,
  no pandas, no PhysiCell on their import path. Plotting lives in `results/`; engine access lives
  in `backend/`.
- No pure-Python loops for anything vectorisable.

## 2. The purity boundary

This is the one rule that is a boundary rather than a preference, because the cost of breaking it
is measured: the moment a summary function takes a path instead of parsed content, the test suite
needs PhysiCell installed and stops running on a laptop. That has happened before, in a
neighbouring repository, and it cost more than the discipline does.

- **Pure:** `domain/`, `summaries/`, and `explore/` when it is written. They take data structures and return data
  structures. They read no file, start no process, consult no clock and read no environment
  variable.
- **Impure:** `backend/`, `results/`, `calib/`, `config.py`. They write directories, launch
  PhysiCell, parse output and read the environment.
- **`config.py` is the only reader of the environment.** Nothing else calls `os.environ`. An engine
  path guessed in two places is an engine path that will differ in two places.
- A run directory is the interface. `backend/` produces it; `summaries/` is handed the parsed
  content, never the path.

## 3. Engineering

- **Extreme minimalism (KISS).** Simple, compact, performant, readable.
- **Pure functions over stateful methods.** `paired_difference(a, b) -> PairedResult` beats a
  `self.run()` that mutates state and writes files.
- **Inputs explicit, outputs explicit.** No globals read inside computation functions.
- **Typed errors, named for the condition.** `RulesNotLoadedError` beats `RuntimeError("bad")`. An
  agent reading an error message has to be able to act on it without reading the source.
- **One folder per experiment.** `experiments/<date>_<id>/` with a `DESIGN.md`, a run script taking
  seeds and conditions as arguments, and an analysis. A helper two experiments need moves into the
  package with a test. Older scripts are never moved: the log cites them by path.
- **Strict architectural adherence.** New code blends invisibly into the existing tree.

## 4. Testing

- Every feature, fix or change ships with tests. Non-regression is strict: all tests pass, new and
  old. `uv run pytest && uv run ruff check .` before every commit.
- **Test names state the invariant, not the function.**
  `test_a_single_pair_has_no_standard_error` beats `test_paired_3`.
- **Never widen a test to make it pass.** A test that was changed to accommodate a failure has been
  deleted, slowly.
- **A gate must be shown failing.** Every gate ships with a test that feeds it a deliberately
  broken input and asserts the refusal. A gate that has never failed has never been tested.
- Tests marked `integration` need an engine and are deselected by default. They assert invariants,
  never numbers: a test that asserts a cell count breaks on every upstream bump and gets deleted
  rather than fixed.

## 5. Research-code specifics

- **Numerical hygiene.** Guard divisions with `maximum(x, 1e-10)`, not `x + 1e-10`. Check
  `isfinite(...).all()` before anything downstream. A standard deviation over one sample is
  undefined, not zero — return `nan` and let the caller decide.
- **Pair where the design allows it.** The same seeds and layouts across conditions, then the
  paired difference with its standard error and t. It reads an effect that an unpaired comparison
  at the same cost would miss.
- **Measure before optimising, and never cache across a code change.** A cache key includes the
  version of the code that produced the value; a cached number whose summary changed is a wrong
  number.
- **Never nest parallel pools.** One process per pinned core, one thread per process.
- **Never weaken the drug penalty.** `w_dose` and the reward formula are fixed unless the owner
  approves. A uniform global scale is fine; a cheaper dose is not.
