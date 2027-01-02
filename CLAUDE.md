# agentic_labo — working rules for an agent

A laboratory that drives PhysiCell end to end: build, accelerate, run, calibrate, decide,
review, log, report. Read [README.md](README.md) for what it is. This file is about working in
the repository.

**The engine is PhysiCell**, upstream 1.14.2. The fork called *PhysiCell vroom vroom* is the
`accelerated` branch of that same engine: it brings only speed (4.0x, measured) and changes no
result. Say "PhysiCell" for the tool and "the accelerated branch" for the fast one; never
present the fork as a second engine, a different model, or a contribution.

The laboratory is general — any PhysiCell model, any question — and has three uses: **build** a
model, **calibrate** it, and **control** it (moving a tumor from cold to hot is a control problem and
a first-class use, not a drift). Build and control have no tool yet: [NEXT.md](NEXT.md) phase 1b. The study it is first being used
for, **calibrate for the decision**, is one case among several: a calibration that fits the data
is not the same as a calibration that keeps the ranking of policies. Build the instrument so that
it serves any model; do not wire that study's assumptions into it.

## The four rules to know before acting

The other six laws constrain a *conclusion*, not an action: read [LAWS.md](LAWS.md) whole before
writing a verdict, not before reading a file. These four prevent failures that are silent and
cannot be detected afterwards.

- **L2 — A run whose rules did not load is an untreated run.** Compare the engine's loaded-rule
  count to the CSV row count. The file existing proves nothing.
- **L1 — A speedup counts only with its correctness check, the thread count and n.** Write the
  check before timing anything.
- **L3 — Five replicates, mean ± sd, computed in that order.** One number per replicate first,
  then mean and sd across replicates; state the replicate unit; never a gate from one run.
- **L7 — A number from one model series is not a comparison for another.**

Plus two standing bans: **never weaken the drug penalty** (`w_dose` and the reward formula stay
fixed unless the owner approves; a global reward scale is fine) and **never push**.

## Only the main session writes the registers

**The main session is the only writer of [LAWS.md](LAWS.md), [CLOSED.md](CLOSED.md),
[VERDICTS.md](VERDICTS.md), [RESEARCH_LOG.md](RESEARCH_LOG.md), [PREREG.md](PREREG.md),
[NEXT.md](NEXT.md) and any shared index such as `reports/README.md`, and it is the only one that
commits.** A subagent returns the text it would have written — a draft registration, a verdict
line, a log entry — inside its report, and writes only files it alone owns: its own
`experiments/<date>_<id>/`, its own worktree, its own `part_<n>.tex`.

This is stated here because this file is loaded into every session in the project while a skill
is loaded only when invoked: a rule that lives only in `/sprint` loses to this file by default.

## Route by task, then read only what the row names

Read nothing from this table until you know which row you are in. Numbers live where they were
measured: cite the row's file, never copy the number into a second file.

| Task | Read, in this order |
|---|---|
| Anything at all | the four rules above. Nothing else is mandatory. |
| "Is this settled?", "did we test X?" | [VERDICTS.md](VERDICTS.md), 24 lines; then the linked log lines |
| "Why was X dropped?" | `grep -n '^## ' CLOSED.md`, that entry only. No reserved re-open condition means do not re-litigate |
| "The plan", "what next?" | [NEXT.md](NEXT.md) — only the plans in force |
| "What was found?" | [RESEARCH_LOG.md](RESEARCH_LOG.md), append-only, opened at a linked line, never whole |
| Propose an experiment | [LAWS.md](LAWS.md) whole, then `/prereg` |
| Run a batch | [docs/PROTOCOL.md](docs/PROTOCOL.md) §3, the three gates; the registration must already be open |
| Build or change a model | `/physicell-model-building`; `/source-a-parameter` for each new constant |
| Make it faster | `/accelerate-physicell-model`, then L1 |
| Train a policy | `/physigym-rl`; the reward formula is frozen |
| Calibrate | L4 and L8; [docs/INVENTORY.md](docs/INVENTORY.md) — nothing exists here yet, and the nearest scaffold is a sensitivity driver, not a fit |
| Write code in `agentic_labo/` | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the purity boundary; [.claude/rules/code_philosophy.md](.claude/rules/code_philosophy.md) |
| Choose a library for a hot path | [.claude/rules/performance.md](.claude/rules/performance.md) — stage 2 is the unprofiled one |
| Write a tool or an MCP server | [docs/UPSTREAM.md](docs/UPSTREAM.md) first: duplicating UQ-PhysiCell or PhysiCell-Studio is a bug |
| Dig one lead | `/dig` |
| Put the claim in a paper or a slide | [docs/PRIOR_ART.md](docs/PRIOR_ART.md) — the mechanism is not novel outside biology |
| Report a result | `/rapport-cours`, then `/report-detailed` |
| End a session that produced a number | `/logentry`, unasked, same turn, then one line. Never push |
| Read a vendored skill | [.claude/skills/VENDORED.md](.claude/skills/VENDORED.md) — five carry paths from the repository they came from, wrong here |

**A number measured elsewhere stays elsewhere.** Cite it with its run conditions; never copy it
into a result of this repository without re-measuring it here.

## Precedence ladder

When two sources conflict, the higher one wins:

1. [RESEARCH_LOG.md](RESEARCH_LOG.md) — a logged, gated result beats everything.
2. [LAWS.md](LAWS.md) and [CLOSED.md](CLOSED.md) — generalizations bought with evidence.
3. This file, and the skills.

A law contradicting a logged result is a bug in the law.

## Architecture in one paragraph

`domain/` and `summaries/` are **pure**: no I/O, no subprocess, no environment read. That is what
lets the whole suite run with no PhysiCell, no C++ toolchain and no GPU. Everything that touches
the world sits in `backend/` (one run: build its directory, execute the engine in it, gate the
result with gates A, B and C), `config.py` (the only reader of the environment) and `results/`
(output readers: the microenvironment matrix and the cell output). So the repository can execute a
run, refuse a void one, and read both a substrate field and a cell frame from it; it still cannot
reduce a *set* of runs to a number. A reader returns data and never a verdict, which is why
`backend/` may import `results/` and `results/` imports nothing of `backend/`. Gate B is the only
gate that opens a file, because a repeat comparison cannot be anything else. The dependency runs
one way: `backend/` may import
`domain/`; `domain/` may import nothing of ours. Authoring operations return a new model and never
mutate their argument, so a rejected edit cannot leave a session corrupt.

## Standing rules

- **Session protocol.** The main session runs `/prereg` before any run that will be read as
  evidence, `/logentry` at the end of any session that produced a result or excluded a direction,
  and `/sprint` when the owner asks to iterate with several agents at once. A subagent runs
  neither: it returns the draft entry in its report.
- **Log without being asked.** When a turn produces a result (a number from a run, a gate, a
  calibration score) the main session runs `/logentry` and commits in the same turn, then says so
  in one line. Do not ask "log it?". Answers with no new number are not logged. **Never push.**
- **The gates are not optional.** Before any batch: the rules loaded (a wrong cwd loads zero
  rules with no warning, so a treated run becomes an untreated run); a repeat run is
  bit-identical; the dose is added or set as the experiment intends. [LAW L2](LAWS.md).
- **A speedup counts only if the results match the reference.** Write the correctness check
  before you time anything. [LAW L1](LAWS.md).
- **Five replicates, mean ± sd, every time.** Reduce one replicate to one number first, then take
  the mean and the sample sd across replicates — never pool the cells, voxels or steps of several
  runs. State the replicate unit (seed, initial condition, parameter set, policy). Never report a
  gate from one run, never a number without n and its unit, never a standard error as an sd. Every
  curve carries a ±1 sd band, per grid point. Comparisons are paired on the replicate unit.
  [LAW L3](LAWS.md).
- **A point is not a calibration.** Report the posterior, or say which parameter is
  unidentified. An unidentified parameter passed to RL is a silent confound. [LAW L4](LAWS.md).
- **Never weaken the drug penalty.** The objective is the most kills for the least drug. `w_dose`
  and the reward formula stay fixed unless the owner approves. A global reward scale is fine.
- **Never mix model series.** Results of one model series stay in that series. A number from
  another series is a different experiment, not a comparison.
- **Every constant is "sourced" or "chosen".** Mark it in the script's CONSTANTS block and in
  the model README. A constant with no source stays "chosen" until it is fitted.
- **A tool describes, it does not program.** A run names a measurement; a filter is a structured
  comparison. When something is unreachable through the tools, add a named measurement or
  reader rather than accepting Python or SQL from the caller.
- **The validator is the product.** When a build or a run fails for something the validator
  could have caught, add the rule and its test. Do not just fix the model and move on.
- **Every validation rule cites what it prevents.** A rule that cannot name the failure it saves
  you from is a guess.
- **Test names state the invariant.** `test_a_wrong_cwd_is_refused_before_the_batch_starts`,
  not `test_gates_3`.
- **Deliberate failures raise a typed error** with a message the caller can act on. Raised bare,
  it reaches the MCP client as "Error executing tool" and the useful part is thrown away.
- **Never widen a test to make it pass.** Do not relax an assertion or mark a test `skip`.
- `uv run pytest && uv run ruff check .` green before every commit. The same two commands run
  on every push and every pull request, in [.github/workflows/ci.yml](.github/workflows/ci.yml).
- **The engine checkout is read, never written.** A borrowed model file is copied out of it and
  the copy is changed; the checkout stays clean so `open_experiment` can record its commit.
  The ban is executable, not prose: `.claude/settings.json` denies the file-writing tools on any
  `PhysiCell*` path, and `.claude/hooks/no_engine_writes.py` refuses the shell forms a path rule
  cannot see — a redirection, `rm`, `sed -i`, a copy whose destination is the checkout, `make -C`
  or a mutating `git -C` on it. Its 16 cases run in CI. A command it lets through is not thereby
  approved.
- **Commits go on main, never pushed.** A capitalised imperative sentence with a reason clause,
  and a body saying what was found and what was deliberately not done. Never `git add -A`.
- **Do not disturb a running station.** Ask the owner before any ssh to a workstation while a
  batch runs there, even read-only, and never run a wide `find` or `grep` on one.

## What stays a human decision

Agents prepare each of these with numbers, then stop:

- the biological choice of the model;
- the definition of the action and of the reward;
- the decision to start a training run;
- the calibration method when two methods disagree;
- any result that leaves the repository (a paper, a report to the directors, a message upstream).

Autonomy is written down: free — local simulations on the P-cores, analyses, log entries,
commits. With approval — ssh, training, deleting data, push, anything outward-facing.

## Things that will bite

- **A wrong cwd loads zero rules, silently.** The log line "Adding rule for X cells" is the only
  evidence. Every treated run becomes an untreated run without it.
- **Two runs in one cwd overwrite each other's `output/`.** One process per core, each in its own
  working directory.
- **Bit-identity holds at one OpenMP thread only.** Above that, multi-cell-per-voxel secretion is
  order dependent, upstream included.
- **After any header change, `rm -f *.o`.** The PhysiCell Makefile has no header dependencies.
- **After changing the physigym C++ extension, reinstall it**
  (`pip install --no-deps --no-build-isolation custom_modules/extending`), or the old code runs.
- **One PhysiCell environment per process.** Never create two in one runtime.
- **Pin cores when timing.** Oversubscription, E-cores and link-order alignment each move a
  timing by 10% or more.
