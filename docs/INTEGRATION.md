# Integration with the real engines

The test suite runs with nothing installed. This document is about the other half: the tests and
tools that need a PhysiCell checkout, a C++ toolchain and a built PhysiGym. They are marked
`integration` and deselected by default.

```sh
uv run pytest                      # pure, seconds, no engine
uv run pytest -m integration       # needs everything below
```

## What has to exist

```sh
export PHYSICELL_ROOT=~/Documents/Git/PhysiCell   # branch: upstream | accelerated | <model>-model
export PHYSIGYM_ROOT=~/Documents/Git/PhysiGym
```

`PHYSICELL_ROOT` points at **PhysiCell** — the engine, upstream 1.14.2. The accelerated branch
(the vroom fork) is a checkout of the same repository and brings only speed; it is a choice of
branch, not a second variable. Never point this at a separate `PhysiCell_vroom_vroom` tree: two
trees is how a measurement ends up comparing two models instead of two solvers.

`agentic_labo/config.py` is the only module that reads these. When one is unset, an integration
test is skipped with a message naming the variable — it does not fail, and it does not quietly
fall back to a guessed path. A guessed engine path is how a run ends up executing a different
model than the one under test.

## The import problem, which is real and costs an afternoon

On the PhD laptop only **one** virtual environment has both PhysiCell and PhysiGym installed:
`PhysiCell/.venv`. Importing `physigym` from anywhere else loads a different checkout — silently,
because the module name resolves. The symptom is a model that behaves almost right.

Two consequences for anything written here:

- Scripts that drive a real engine state their interpreter explicitly. The PhD's harnesses hard-code
  it (`.../PhysiCell/.venv/bin/python` in `immune_gym/gates.py`), which is correct in spirit and
  wrong in form; `config.py` holds it here, in one place.
- `sys.path` needs three entries, not one, to reach the engine, the environment and the model
  overlay. Installing PhysiGym **overlays model files onto `physigym/envs`**, so the installed
  package and the repository are not the same tree, and which one is on the path decides which
  model runs.

## Build, and the rebuild that is easy to forget

A fix in C++ does nothing until the project is rebuilt. The worker-segfault-on-reset fix landed in
the vroom fork and in PhysiGym on 2026-11-23 and **requires a rebuild**; an unrebuilt checkout
still replays initial-condition seeds after a worker dies, which silently duplicates initial
conditions inside a batch. `physicell_build` therefore records the commit it built and the time it
built it, and `physicell_batch` refuses to start when the recorded build is older than the source
it came from.

## The working directory, which is load-bearing

PhysiCell resolves the rules CSV relative to the working directory and loads **zero rules without
a warning** when it cannot find it. Every run then looks like an untreated run wearing a treated
label ([LAW L2](../LAWS.md), gate A of [PROTOCOL.md](PROTOCOL.md)).

So: one working directory per run, created by `backend/run.py`, with the configuration and the
rules CSV copied in, and the loaded-rule count read back from the engine's output and compared
against the CSV's row count. The comparison is the gate; the existence of the file is not.

## One engine, several branches

**Decided 2026-12-29: one PhysiCell checkout, not four.** The PhD accumulated four sibling trees —
a working tree, a pristine 1.14.2, the accelerated fork and a cold-model worktree — and the cost of
that layout is a question nobody can answer: *which accelerations does this tree carry?* Comparing
two unrelated directories requires a manual diff that has never been run.

One fork with named branches answers it with `git`:

| Branch | What it is |
|---|---|
| `upstream` | pristine PhysiCell 1.14.2, untouched. The **denominator of every speedup claim** ([L1](../LAWS.md)). |
| `accelerated` | the accelerated BioFVM solver, what the PhD calls the vroom fork |
| `<model>-model` | one branch per model series, branched from `accelerated` |

`PHYSICELL_ROOT` names the repository; the **branch** is what a measurement reports, and
`config.py` records both the branch and the commit with every run.

What this buys, concretely:

- A speedup is `git diff upstream..accelerated` plus two measurements on the same model. Both
  halves of [L1](../LAWS.md) become mechanical.
- "Which accelerations did this model branch inherit?" becomes `git merge-base accelerated
  <model>-model` and a diff — the question that is currently open only because the two PhD trees
  were never compared.
- A fix lands once. The worker-segfault fix had to be applied per tree; on branches it is one
  commit and a merge.

Switching branches changes the C++ source, so **every branch switch invalidates the build**. The
build record (branch, commit, time) is what `physicell_batch` checks before it starts; a batch run
after a switch without a rebuild is running the previous branch's binary.

Model series still do not mix ([L7](../LAWS.md)). A number measured on one model branch is not a
number about another, however similar the two look — branches make the provenance legible, they do
not make the numbers transferable.

**Migration is not done.** The four PhD trees still exist and still hold the running work; nothing
here moves them. This section states the layout this repository assumes, and `config.py` accepts a
branch name from the first commit so that nothing has to change later.

## Cost, and not disturbing a running station

Batches run on shared machines. Before any `ssh`, including a read-only one, ask whether something
is running there — a wide `find` or `grep` on a loaded station is itself a disturbance. This is a
standing rule in [CLAUDE.md](../CLAUDE.md), repeated here because it is the integration layer that
reaches out of the laptop.

`physicell_batch` writes `cost.csv` (wall time, cores, retries) for every batch, so the budget of
the expensive arm — ABC-SMC, whose cost is **not measured** — becomes a measurement rather than an
estimate the first time it is run.

## Integration tests, and what they are allowed to assert

An integration test asserts an invariant, not a number: that the rules count matches, that a
repeated seed reproduces, that the substrate field is non-zero where the dose was commanded. It
never asserts a return or a cell count, because those move with the engine version and a test that
breaks on every upstream bump gets deleted rather than fixed.

Numbers belong in [RESEARCH_LOG.md](../RESEARCH_LOG.md), where they carry a date and a machine.
