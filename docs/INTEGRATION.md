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
export PHYSICELL_ROOT=~/Documents/Git/PhysiCell_vroom_vroom
export PHYSIGYM_ROOT=~/Documents/Git/PhysiGym
```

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

## Engines are plural, and must not be mixed

| Checkout | What it is |
|---|---|
| `PhysiCell` | the PhD's working tree, and the only `.venv` with both modules |
| `PhysiCell_2` | pristine 1.14.2, the reference for every speedup claim |
| `PhysiCell_vroom_vroom` | the fork, `main` at `516fb300`, accelerated BioFVM |
| `PhysiCell_cold` | worktree, branch `cold-model` at `d546d2d5`, the cold-to-hot model |

A speedup is the ratio of two measurements on **the same model** with the same results
([L1](../LAWS.md)). `PhysiCell_2` is the denominator. Which accelerations `cold-model` inherited
from `main` is untested — the trees have not been compared — so no speedup may currently be quoted
for the cold model at all.

Model series do not mix either ([L7](../LAWS.md)). A number measured on the thesis model is not a
number about the cold model, however similar the two look.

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
