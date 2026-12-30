# Pre-registrations

The criterion, written before the data exist. Append-only, like the log.

Why this file exists: a simulation can be re-run until it agrees, and a spatial summary can be
chosen after seeing the result. Both are invisible in the final number. Writing the reading
down first is the only cheap defence, and it costs one paragraph.

**Before registering anything, read [CLOSED.md](CLOSED.md).** Most registrations that get
written are for questions already answered no.

## Format

```markdown
## R<n> — <title>            (registered <date>, status: open | closed)

**Hypothesis.** <one sentence, falsifiable>
**Success.** <the number and the threshold that would confirm it>
**Kill.** <the number and the threshold that would end it; must be reachable>
**Control.** <what is run alongside so the result is readable>
**Power.** <how many seeds, and the effect that many seeds can detect>
**Reads.** <every quantity that will be looked at; anything not listed is exploratory>
**Override.** <what would make me keep going past the kill line — usually "nothing">
```

`Reads` is the part that does the work. A quantity examined but not registered goes in the log
as exploratory and cannot support a verdict on its own.

## Closing a registration

A registration closes by writing its outcome into [RESEARCH_LOG.md](RESEARCH_LOG.md) and
flipping `status` here. Confirmed, killed and inconclusive are all closures. A registration left
open with its run finished is a loose end, and the session protocol in [CLAUDE.md](CLAUDE.md)
lists it as one.

---

## R1 — The synthetic twin: does calibration beat drawing from the prior? (registered 2026-12-29, status: closed 2026-12-30, **partial**)

**Outcome.** Not a kill: both searches beat the control on the rate, by a factor **6** (evolution
0.040 ± 0.041 against 0.238 ± 0.162) and a factor **4** (random 0.058 ± 0.070). The registered
success line is **not** met, because it asked for two things and only the first held: the mean
error is below half the control's, but the ±1 sd intervals overlap — evolution reaches
[0.000, 0.081] against the control's [0.076, 0.400], an overlap **0.005 wide**. At n = 5 the
control's sd is set by its best and worst draw, so the second clause was a stricter test than
intended; it is reported as written and not relaxed after the fact. The adhesion prediction held:
random ends **worse** than the control (0.602 ± 0.254 against 0.581 ± 0.260).
Entry: [log L306](RESEARCH_LOG.md#L306).

**Correction to the wording below, not to the reading (2026-12-30).** Line 78 and line 95 call the
forward model "the stock reference model" and "the stock file". That is wrong and it is my error:
the model is **not** PhysiCell's own template. It is the three-cell-type tumor-microenvironment
configuration found in the engine checkout this repository was pointed at, and it is **not
distributed with this repository** — this repository supplies no model, it drives the one the
operator configures through `PHYSICELL_ROOT`. Every number of R1 stands: the runs, the seeds and
the parameter values are unchanged, and the engine checkout was read, never written. What changes
is only that a reader cannot reproduce R1 without that configuration, and the text must not have
implied otherwise.

**Hypothesis.** On a known truth observed through noisy pseudo-biopsies, a search at a fixed
budget recovers the tumor cycle rate, and does **not** recover the tumor-tumor adhesion.

**Success.** On the rate, the relative error |θ̂ − θ|/θ, mean ± 1 sd over 5 replicates, is below
**half** the control's mean error, and the two ±1 sd intervals do not overlap.

**Kill.** The search does not beat the control on the rate. The observation set or the budget is
then wrong, and no second calibration method is compared until that is fixed.

**Control.** The **first prior draw** of each replicate, evaluated and kept. It is a draw from the
prior at a budget of one, it costs nothing extra because the search spends it anyway, and it is
exactly the question "is this better than guessing".

**Power.** 5 replicates, each with its own measurement-noise draw and its own search seed. The
truth is one parameter point and the engine is deterministic given its seed, so the replicate unit
is **the noise draw plus the search seed**, not the simulation. With n = 5 the registered criterion
(a factor 2 in the mean, with disjoint ±1 sd intervals) is what this design can see; a 20%
difference is not.

**Reads.** Recovered θ̂ per replicate for both parameters; the relative error of each against the
truth; the same two errors for the control; the discrepancy of the best point; the number of engine
calls spent; the wall time. Nothing else. The per-time residuals, the trajectory shape and anything
read from a frame other than the four biopsy frames are exploratory.

**Override.** Nothing.

### What was fixed before the truth was run, and what was known

The forward model is the stock reference model on PhysiCell 1.14.2, at the horizon **720 min**,
with pseudo-biopsies at **180, 360, 540 and 720 min**. t = 0 is not read: the initial condition is
fixed, so every run reports 228 tumor cells there and it carries no information.

- **θ1** = the tumor cycle `phase_transition_rate`, prior U[1.0e-3, 4.0e-3] /min, **truth 2.5e-3**.
- **θ2** = the tumor `cell_cell_adhesion_strength`, prior U[0.1, 2.0] µm/min, **truth 1.0**.
- **Observation** = tumor count (lognormal noise, 10%) and radius of gyration (additive noise,
  sd 1.0 µm) at each of the four times, compared through
  [`summaries/discrepancy.py`](agentic_labo/summaries/discrepancy.py).
- **Budget** = 40 engine calls per replicate per method, declared here and recorded in `cost.csv`.
- **Common random numbers**: the truth and every evaluation run at the same simulation seed (5),
  so the objective is a deterministic function of θ and the only stochastic part of a replicate is
  its measurement-noise draw. A seed that changed with the evaluation would add simulation noise to
  the objective, which is a harder problem and a different registration. *(Added 2026-12-29, after
  R1 was first written and before the truth was run: the first version of R1 left the simulation
  seed unstated, which is a specification missing, not a reading changed.)*

Both truth values differ from the stock file (3e-4 and 0.4), so "the stock configuration" is not
the answer.

Known before registering, from a feasibility probe of 6 parameter points at this horizon — a probe
of the cost and the range, not of the truth point, which has not been run:

- The engine **aborts** (`std::bad_alloc`) above roughly 3400 agents. That is why the prior on the
  rate stops at 4.0e-3, which reached 2611 cells at 720 min; 6.0e-3 aborted before 720.
- One engine call runs **4 bit-identical episodes** (`main.cpp:49`), so three quarters of every
  call is waste and only `episode00000000` is read. A call costs 40–155 s, rising with the count.
- Adhesion is not silent on the count: 0.4 → 2.0 cut the final count by **22%** (1435 → 1125). It
  moves the radius of gyration by about **1 µm**, which is the declared noise, and it moves it
  **non-monotonically** between 0.1 and 0.4 (18.75 against 19.54 µm).

The prediction that θ2 is not recovered comes from those last two lines. It is registered as a
prediction and not as a finding, and the failure mode it describes — a parameter the data cannot
constrain, named rather than silently fixed — is what [L4](LAWS.md) asks for.
