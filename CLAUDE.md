# agentic_labo — working rules for an agent

A laboratory that drives PhysiCell end to end: build, accelerate, run, calibrate, decide,
review, log, report. Read [README.md](README.md) for what it is. This file is about working in
the repository.

**The engine is PhysiCell**, upstream 1.14.2. The fork called *PhysiCell vroom vroom* is the
`accelerated` branch of that same engine: it brings only speed (4.0x, measured) and changes no
result. Say "PhysiCell" for the tool and "the accelerated branch" for the fast one; never
present the fork as a second engine, a different model, or a contribution.

The laboratory is general — any PhysiCell model, any question. The study it is first being used
for, **calibrate for the decision**, is one case among several: a calibration that fits the data
is not the same as a calibration that keeps the ranking of policies. Build the instrument so that
it serves any model; do not wire that study's assumptions into it.

## Reading order

1. [LAWS.md](LAWS.md) — the cheapest gate. Most proposals die there in ten lines.
2. [docs/UPSTREAM.md](docs/UPSTREAM.md) — what exists outside and refuses to do what we need.
   **Read it before writing a tool**: duplicating UQ-PhysiCell or PhysiCell-Studio is a bug.
3. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — the layers and the purity rule.
4. [docs/PROTOCOL.md](docs/PROTOCOL.md) — register, run, gate, log.

## Find things cheaply

- **"What is settled", "did we test X"** means [VERDICTS.md](VERDICTS.md): one line per question
  with a link into the log. Grep it before proposing anything.
- **"Why was X dropped"** means `grep -n '^## ' CLOSED.md`. A closure names its re-open
  condition when one is reserved; without one, do not re-litigate.
- **"The plan", "what next"** means [NEXT.md](NEXT.md). It holds only the plans in force.
- **"What was found"** means [RESEARCH_LOG.md](RESEARCH_LOG.md), append-only. Open it at a
  linked line (`sed -n 'Nn,+40p'`), never whole.
- **"How fast is it", "which dt"** means the skill `/accelerate-physicell-model`: the ladder of
  techniques, the measured gain of each, and the correctness check each one needs.
- **"How do I build a model"** means `/physicell-model-building`, and the reference models it
  names in `ref_models/grammar_samples`.
- **"How do I train"** means `/physigym-rl`.
- **"How do I calibrate"** means `/calibrate`: summaries first, then the method, then the
  identifiability gate before any RL.
- **"Add a tool to the server"** means `/mcp-tooling`.
- **A number in the thesis**: it lives in the PhD repository, not here. Cite it, do not copy it
  without its source.

## Precedence ladder

When two sources conflict, the higher one wins:

1. [RESEARCH_LOG.md](RESEARCH_LOG.md) — a logged, gated result beats everything.
2. [LAWS.md](LAWS.md) and [CLOSED.md](CLOSED.md) — generalizations bought with evidence.
3. This file, and the skills.

A law contradicting a logged result is a bug in the law.

## Architecture in one paragraph

`domain/`, `summaries/` and `explore/` are **pure**: no I/O, no subprocess, no environment read.
Everything that touches the world sits in `backend/` (subprocesses), `results/` (output readers)
and `config.py` (environment). That is what lets the whole suite run with no PhysiCell, no C++
toolchain and no GPU. Authoring operations return a new model and never mutate their argument,
so a rejected edit cannot leave a session corrupt. The dependency runs one way: `backend/` may
import `domain/`; `domain/` may import nothing of ours.

## Standing rules

- **Session protocol.** `/prereg` before any run that will be read as evidence; `/logentry` at
  the end of any session that produced a result or ruled out a direction; `/sprint` when the
  owner asks to iterate with several agents at once.
- **Log without being asked.** When a turn produces a result (a number from a run, a gate, a
  calibration score) run `/logentry` and commit in the same turn, then say so in one line. Do
  not ask "log it?". Answers with no new number are not logged. **Never push.**
- **The gates are not optional.** Before any batch: the rules loaded (a wrong cwd loads zero
  rules with no warning, so a treated run becomes an untreated run); a repeat run is
  bit-identical; the dose is added or set as the experiment intends. [LAW L2](LAWS.md).
- **A speedup counts only if the results match the reference.** Write the correctness check
  before you time anything. [LAW L1](LAWS.md).
- **Five seeds, mean ± sd, every time.** Never report a gate from one seed, never a number
  without n and its unit. Every curve carries a ±1 sd band over seeds. [LAW L3](LAWS.md).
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
- `uv run pytest && uv run ruff check .` green before every commit.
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
