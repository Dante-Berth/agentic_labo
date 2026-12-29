# Closed

Directions ruled out, numbered, with links. A closure says what was tried, what killed it, and
whether a re-open condition is genuinely reserved. Without a reserved condition, do not
re-litigate: propose it again only with evidence that overturns the entry.

A closure is promoted here from [VERDICTS.md](VERDICTS.md) when the direction will predictably be
re-proposed from another angle. Never delete an entry.

---

## 1. CellTRIP as a replacement for PhysiCell

**Proposed** 2026-12-22: with enough single-cell data, infer a virtual cell environment and drop
the agent-based simulator, so the RL agent acts in the learned model.

**Killed on reading the preprint** (bioRxiv 10.1101/2025.11.21.689815, Kalafut et al., University
of Wisconsin-Madison; the full text was read except the equations, which are images, and
supplements S1 to S7):

- No action space of the kind the problem needs. Perturbation is feature knockdown — a gene set
  to zero — not a dose that diffuses in space and time.
- Simulated time is not calibrated to real time. The paper selects the timestep that corresponds
  to 24 h by hand, so no constant converts into a per-capita rate.
- No interpretable rates. Proliferation, death and state transition appear only as a future
  direction in the discussion.
- No out-of-distribution evaluation. Held-out tests are interpolations; the 24 h trametinib point
  was held out, then matched against a manually chosen timestep of the trajectory.
- The one quantitative drug benchmark is a single dataset (13,713 cells, 5,992 treated, McFarland
  et al. 2020), one proxy knockdown (MAP2K1/MAP2K2 for trametinib): MSE 3.87 and Pearson delta
  0.650, against CPA 5.52 / −0.092 and GEARS 68.74 / 0.414. Good against two comparators on one
  dataset; silent on whether a policy trained in it transfers.

**Re-open condition, reserved.** A learned environment is admissible when it carries a dose-like
action, a calibrated time axis, and an evaluation of a *policy* trained in it against the
simulator it was fitted from. That is phase 2 of [NEXT.md](NEXT.md), and it uses PhysiCell as the
oracle rather than trusting the learned model. CellTRIP may still be useful as related work and
as a source of transition structure; it is not a simulator for control.

---

## 2. `msns4/PhysiLearn` as a source of calibration data

**Proposed** 2026-12-22: take the data from `github.com/msns4/PhysiLearn` to build the calibration
target.

**Killed on reading the repository.** It is a webcam physics teaching application: OpenCV object
tracking of a toy car or a tennis ball, distances in pixels, a stated limitation that "pixel
distances are **not** centimeters". It holds no cell, gene or tumor data of any kind. The name
collides with Sergi Aïf's `PhysiLearning` (reinforcement learning on PhysiCell with an ODE /
ABM double fidelity), which is a different project.

**Re-open condition:** none for this repository. The other `PhysiLearning` has not been read and
is not covered by this closure.

---

## 3. Deriving ABM rates from a learned single-cell model

**Proposed** 2026-12-22, as a weaker fallback after entry 1: keep PhysiCell, but take
proliferation, death and polarization rates inferred by a learned model as priors for
calibration.

**Killed in the same reading.** The learned model reports no such rates, and its time axis is not
calibrated, so nothing in it converts into a rate with a unit. A prior taken from it would be a
number with no dimension attached.

**Re-open condition, reserved.** Single-cell time courses themselves (the trametinib series, 4 h
to 48 h) can constrain response parameters directly — the arrested fraction, the apoptotic
fraction at each timepoint — through ABC on spatial and temporal summaries. That route needs no
learned model and is not closed. It is a candidate for [NEXT.md](NEXT.md) once the synthetic twin
works.

---

## 4. Rebuilding the model-construction layer

**Proposed** implicitly by the first sketch of the project: write our own pipeline from gene
regulatory network to Boolean model to PhysiCell configuration.

**Killed on reading upstream.** `marcorusc/agentic_system_for_modelling` already does it, with a
restricted specialist per stage, approvals bound to the exact reviewed state, and a gate script
that must pass before a downstream stage. Duplicating it buys nothing and costs weeks. See
[docs/UPSTREAM.md](docs/UPSTREAM.md).

**Re-open condition:** if an exported configuration bundle cannot be made to run on the vroom fork
with a small adapter, the engine coupling is reconsidered — not the construction layer itself.
That test is step 1 of [NEXT.md](NEXT.md).
