# 2026-12-29 — The synthetic twin

Runs [PREREG.md](../../PREREG.md) **R1**. The registration is the contract; this file only says how
it is executed. Nothing here may change a reading R1 fixed.

## The question

A known truth is observed through noisy pseudo-biopsies. Does a search at a declared budget recover
the parameters, and does it beat drawing once from the prior? The prediction registered before the
truth was run: **the cycle rate yes, the adhesion no**.

## What runs

| | |
|---|---|
| Forward model | the configured model (see below), PhysiCell 1.14.2, horizon 720 min, biopsies at 180/360/540/720 |
| θ1 | tumor cycle `phase_transition_rate`, prior log-uniform [1.0e-3, 4.0e-3] /min, truth **2.5e-3** |
| θ2 | tumor `cell_cell_adhesion_strength`, prior uniform [0.1, 2.0] µm/min, truth **1.0** |
| Observation | tumor count (lognormal 10%) and radius of gyration (additive, sd 1.0 µm) |
| Methods | `random` (i.i.d. draws) and `evolution` (a (2,6)-ES in the unit cube), equal budget |
| Budget | 40 engine calls per method and replicate, 400 in all plus the truth |
| Replicates | 5; replicate *r* uses noise seed 1000+*r* and search seed 2000+*r* |
| Control | the first proposal of each search, which is a draw from the prior |
| Simulation seed | 5 everywhere, truth included (common random numbers, see R1) |

## The model is an input, not part of this repository

This repository distributes **no PhysiCell model**. It drives the engine and the configuration that
the operator points it at through `PHYSICELL_ROOT`, and it only ever **reads** that checkout —
every file it writes goes to the working directory given on the command line.

The configuration R1 ran on is a three-cell-type tumor-microenvironment model (a proliferating
tumor, a cytotoxic population and a macrophage population, six rules, a 63 × 63 µm domain,
`use_2D`) that lives in the engine checkout and is not redistributed here. A reader with a
different configuration will get different numbers from the same code, which is the point: what is
reusable here is the protocol, the gates and the search, not this truth value.

Two consequences of that particular domain, measured rather than assumed, both of which matter for
reading R1:

- **The tumor reaches the boundary.** At 720 min and the higher rates the radius of gyration is
  17–19 µm in a box of half-width 31.5 µm, so the extent saturates. That is part of why it answers
  the adhesion **non-monotonically** and why R1 could not recover that parameter from it.
- **A cell occupies about 4 µm²** at these counts, so the nearest-neighbour spacing is of order
  1.2 µm. A channel's declared noise has to be set against that scale and not against an intuition
  formed on a larger model.

## How to run it

```sh
export PHYSICELL_ROOT=~/Documents/Git/PhysiCell          # built, branch recorded in results.json
uv run python experiments/2026-12-29_twin/run_twin.py --work /somewhere/with/10GB
uv run python experiments/2026-12-29_twin/analyse_twin.py
```

`--budget 2 --replicates 1 --methods random --workers 2 --batch 2` is the smoke test; it costs
about two minutes and exercises the whole path, truth included.

## Three things that cost compute and are worth knowing before repeating this

- **One engine call runs four bit-identical episodes** (`main.cpp:49` of the engine checkout).
  Measured: the four episodes of a call return the same counts and the same radius to the last
  digit, so they are not replicates and three quarters of every call is waste. Only
  `episode00000000` is read. Removing the loop needs a model branch and a rebuild, which is
  deliberately not done here, because it would change the binary in the middle of a registration.
- **The frames are deleted as they are read.** A call writes up to 55 MB of cell matrices and the
  design is 400 calls. `run.json` and `stdout.log` are kept, so gate A's verdict on every call
  survives; `--keep` keeps everything.
- **Workers are pinned one per physical core.** On this machine CPUs 0–11 are six P-cores with two
  threads each, so six workers on "the first six CPUs" would be three cores doing twice the work
  and three cores idle. `backend/batch.py` picks 0, 2, 4, 6, 8, 10.

## What is deliberately not in this experiment

- **The misspecified arm** of [NEXT.md](../../NEXT.md) step 4 — the same recovery with one rule
  removed from the truth — is the second half of that step. It runs after R1 closes, because its
  reading is "how much worse than the well-specified case", and that needs the well-specified case
  first.
- **CMA-ES, Bayesian optimisation and ABC-SMC** (step 3) arrive with their own registration. R1
  asks the cheaper question first: whether anything at all beats the prior on this model.
