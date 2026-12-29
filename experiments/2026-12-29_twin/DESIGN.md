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
| Forward model | the stock reference model, PhysiCell 1.14.2, horizon 720 min, biopsies at 180/360/540/720 |
| θ1 | tumor cycle `phase_transition_rate`, prior log-uniform [1.0e-3, 4.0e-3] /min, truth **2.5e-3** |
| θ2 | tumor `cell_cell_adhesion_strength`, prior uniform [0.1, 2.0] µm/min, truth **1.0** |
| Observation | tumor count (lognormal 10%) and radius of gyration (additive, sd 1.0 µm) |
| Methods | `random` (i.i.d. draws) and `evolution` (a (2,6)-ES in the unit cube), equal budget |
| Budget | 40 engine calls per method and replicate, 400 in all plus the truth |
| Replicates | 5; replicate *r* uses noise seed 1000+*r* and search seed 2000+*r* |
| Control | the first proposal of each search, which is a draw from the prior |
| Simulation seed | 5 everywhere, truth included (common random numbers, see R1) |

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
