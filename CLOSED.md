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

---

## 5. Re-weighting the observation channels

**Proposed** by [R2](PREREG.md)'s kill clause and registered as R3: the discrepancy divides each
channel by its declared noise, so a channel whose noise was set generously is quietly down-weighted,
and re-weighting should recover the rate accuracy R2 traded away for the adhesion.

**Killed on R3 arm A, for zero engine calls.** Over the five registered weightings, the random-search
adhesion error spans 0.221 to 0.366 against a control of 0.295 ± 0.194 — nothing escapes the spread
of the quantity it is meant to move. Every weighting trades the two parameters in opposite
directions, and the registered selection rule returned the control itself, so arm B had nothing to
test and its 200 engine calls were never spent.

**The reason first given here was wrong, corrected 2026-12-31.** It said that with the radius inert
the discrepancy has "two live channels for two parameters", so re-weighting can only trade them. That
counts channels where a **rank** statement is needed: the observation is 3 channels at 4 biopsy times,
i.e. **12 scalar observables for 2 parameters**. A Fisher analysis over the 399 recorded observations
gives corr(log rate, adhesion) = **−0.23** and sd(adhesion) = **0.25** against a prior sd of 0.549 —
**weakly identified and nearly orthogonal, not degenerate**. Every measured result sits exactly at
that 0.25 bound, which is the real finding: the bound is the information, not the search.

**The kill clause was also unfalsifiable, and that is why this entry stays closed on weaker grounds
than it claims.** The clause compared a mean shift against ±1 sd **across replicates** (0.194) rather
than the standard error of the paired per-replicate difference the design provides. W3 against W1 is
−0.074 ± 0.252, se 0.113; a threshold at 0.66 of the quantity's own magnitude cannot fire. This is the
third drafting defect of the same family in three registrations.

**Re-open condition, rewritten.** Two conditions now reopen it, and the first is new: a channel whose
**declared noise exceeds its measured reproducibility by more than 2x** — the spacing was declared at
0.05 against a measured seed spread of **0.0144**, so the registration itself down-weighted the one
live channel it was testing, and declaring it at its measured spread moves sd(adhesion) 0.248 → 0.122.
That is a correction the kill clause closed by accident. Second, and as before: arm A is exact for
random search only, because a random search's evaluated set
does not depend on the weighting that scored it. An adaptive search's **trajectory** does. If a later
study shows a weighting changing where an evolution strategy or a Bayesian search *goes* — not merely
which of a fixed set it picks — by more than the spread of the error, the weighting reopens for
adaptive methods, never for the selection among evaluated points, which is settled.

**The first condition is already met, so this entry is closed only in part.** 0.05 against 0.0144 is
3.5x, above the 2x the condition names. What stays closed is *searching over weightings as a free
criterion*, which is what R3 registered and what arm A answered. What is **open** is declaring each
channel at its measured reproducibility, which is not a search over criteria but a correction of a
number the registration got wrong — and which the R3 replay pattern can evaluate exactly, at zero
engine calls, on the records already committed.
