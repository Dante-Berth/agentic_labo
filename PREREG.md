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

---

## R2 — Does a local-packing channel recover the parameter the extent could not? (registered 2026-12-30, status: closed 2026-12-30, **partial**)

**Hypothesis.** Adding the median nearest-neighbour spacing as a third observation channel recovers
the tumor-tumor adhesion, which [R1](#r1--the-synthetic-twin-does-calibration-beat-drawing-from-the-prior-registered-2026-12-29-status-closed-2026-12-30-partial)
could not recover from the count and the radius of gyration alone. The rate stays recovered.

**This is a paired design, and that is deliberate.** Everything but the channel is held at R1's
value: the same truth (2.5e-3, 1.0), the same prior, the same horizon and biopsy times, the same
simulation seed 5, the same budget of 40, the same noise seeds 1000+r and search seeds 2000+r. The
noise is drawn in the order counts, radii, spacings, so the count and radius noise of replicate *r*
is **bit-identical** to R1's, and the first proposal of each search — the control — is the same
point R1 evaluated. The comparison is therefore per replicate, not between two independent
experiments, and the control's spread does not enter it.

**Success.** On the adhesion, the relative error is below **half** of R1's error for the same method
and the same replicate, in at least **4 of the 5** replicates, and the mean over replicates is also
below half of R1's mean.

*Why this and not R1's criterion.* R1 asked for disjoint ±1 sd intervals against the control and
failed that clause while passing the factor, because at n = 5 the control's sd is set by its best
and its worst prior draw. Pairing removes that term instead of relaxing the threshold: the factor 2
is kept, and a per-replicate sign requirement is **added**. This is a stricter test of the same
effect, not a weaker one, and it is registered before the channel has ever been scored.

**Kill.** The adhesion error is not below R1's in at least 3 of the 5 replicates. The channel then
sees the adhesion in a one-factor probe and not in a calibration, and the next thing examined is how
the three channels are weighted against each other in the discrepancy — not a fourth channel.

**Guard on the rate.** Adding a channel dilutes the others. If the rate error rises above the
control's mean of R1 (0.238), the observation set has been made worse overall and that is reported
as a failure of R2 even if the adhesion improves.

**Reads.** Per replicate and per method: recovered θ̂ for both parameters, the relative error of
each, the error of the control, the best discrepancy, the engine calls, the wall time; and the
paired difference against R1 on the adhesion. Nothing else. Which of the three channels dominates
the discrepancy at the best point is exploratory.

**Override.** Nothing.

### What was fixed before this ran

- **The channel** is the median of `neighbor_spacing` over the tumor cells at each biopsy time — the
  distance from each cell to its nearest other tumor cell, self match excluded.
- **Its declared noise is 0.05 µm**, additive, set by the rule R1 used for the radius: about four
  times the run-to-run spread over simulation seeds. Measured on the configured model, that spread
  is **0.0144 µm** for the spacing and **0.2557 µm** for the radius, and R1 declared the radius at
  1.0 µm, a factor 3.9. The same factor on the spacing gives 0.056, rounded to 0.05. The noise is
  not chosen to make the channel work.
- **A local density was measured and rejected** before registering, at radii 3, 5, 8, 12 and 25 µm.
  At every radius it tracked the rate (7–9 seed sd) far more than the adhesion (1.6–2.6), so it
  would have added a second reading of the count. The spacing tracks the adhesion at 9.0 seed sd.

Known from that probe of 17 runs, and the reason to predict success — a probe of one factor at a
time, not of the calibration, which has not been run:

- At a **matched count** (938–1008 tumor cells, a spread under 1.5 seed sd), the spacing orders the
  adhesion: 1.216, 1.146, 1.137, 1.086 µm for 0.70, 1.00, 1.40, 2.00. Between 0.10 and 0.70 it is
  flat to within the seed spread, so the bottom of the prior is expected to stay unresolved.
- The radius of gyration over the same points is 17.636, 17.483, 18.032, 16.955 — **non-monotone**,
  which is R1's failure reproduced in one factor.
- The tumor **reaches the domain wall**: 17–19 µm of gyration in a box of half-width 31.5 µm, so
  the extent saturates and cannot be the channel for a mechanical parameter here.

---

## R3 — Can the channel weighting recover the rate R2 gave back, without losing the adhesion it won? (registered 2026-12-30, status: closed 2026-12-30, **killed on arm A, arm B not run**)

**Hypothesis.** [R2](#r2--does-a-local-packing-channel-recover-the-parameter-the-extent-could-not-registered-2026-12-30-status-closed-2026-12-30-partial)
bought the adhesion with the rate: the adhesion error fell from 0.466 to 0.161 and the rate error
rose from 0.040 to 0.068, both for the evolution strategy. The discrepancy is the root mean square
over channels, each divided by its declared noise, so a third channel of equal weight necessarily
dilutes the two that were already working. Re-weighting the three channels recovers at least half of
the lost rate accuracy while keeping the adhesion gain. This is the move R2's own kill clause named,
and no fourth channel is added.

**Two arms, and only one of them costs engine time.**

*Arm A — re-scoring, zero engine calls.* `RandomSearch.ask` draws from the prior with its own
generator and never reads a score, so the 40 points a replicate evaluated are fixed by the search
seed alone, whatever weighting scored them. Re-scoring those recorded points under a new weighting
and taking the new argmin is therefore **not an approximation of** the random search at that
weighting — it is that search, exactly. Every evaluation of R2 stores its clean simulated
observation and every replicate stores its noisy pseudo-biopsy, so the whole arm reads
`results_r2.json` and spends nothing. Arm A covers the five registered weightings below, random
search only.

*Arm B — the test, 200 engine calls.* The evolution strategy proposes from its own scores, so a
weighting changes which points it evaluates and it cannot be re-scored. Arm B runs it at the **one**
weighting arm A selects, over the same 5 replicates and the same budget of 40. Expected cost about
1.6 core-hours, read net of the size model (see R2's log).

**Arm A selects, arm B tests, and they are not the same data.** Arm A chooses the weighting; its own
numbers are therefore a selection and are reported as such, never as a result. Arm B is new engine
calls at a criterion fixed below before arm A has been run.

**The registered weightings.** Multipliers on (count, radius, spacing); a weight *w* on a channel
means dividing that channel by `scale / w`, so W1 reproduces R2 exactly.

| | count | radius | spacing | what it asks |
|---|---|---|---|---|
| W1 | 1 | 1 | 1 | R2 itself, the control |
| W2 | 1 | 1 | 2 | does the spacing deserve more than parity? |
| W3 | 1 | 1 | 4 | and much more? |
| W4 | 1 | 0 | 1 | does the radius still contribute once the spacing is there? |
| W5 | 1 | 0.5 | 2 | the radius demoted rather than removed |

No weighting outside this table is scored. A grid that grows after the numbers are seen is a search
over criteria.

**Arm A's own gate, and it is not optional.** At W1 the re-scoring must reproduce R2's random-search
result for all 5 replicates — the same selected point and the same error, exactly. A re-scoring that
cannot reproduce the run it re-scores measures its own bug. *Measured before registering: all 399
successful evaluations of R2 re-score to a difference of exactly 0, so the mechanism is known to be
exact; the per-replicate selection is still asserted as a gate, because the argmin is the part the
digests do not cover.*

**Selection rule for arm A — fixed now.** The weighting carried to arm B is the one with the lowest
**rate** error mean among those whose adhesion error mean is at or below W1's (0.295 for random
search). If no weighting satisfies that, the kill clause below applies. Ties are broken toward the
smaller spacing weight, because the smaller change to a registered metric is the one to prefer.

**Success (arm B, the evolution strategy, 5 replicates).** Both at once:

- the **rate** error mean is **below 0.054** — half way back from R2's 0.068 to R1's 0.040 — and
- the **adhesion** error mean is **not above 0.200**, which is R2's 0.161 plus a quarter of its
  spread of 0.098.

*Why two thresholds and not one combined number.* The object under test is a trade, and any single
number that combines the two parameters would need a weighting of its own, which is the very thing
being measured. Both parameters are named, both are given a direction, and neither can be bought
with the other.

**Kill.** No registered weighting moves the random-search adhesion error outside ±1 sd of its R2
value, 0.295 ± 0.194. The weights then do not matter at the scale the error varies over, the channel
set is what limits the recovery, and the weighting direction is closed rather than left pending —
which is the clause this study's entry in [IDEAS.md](IDEAS.md) wrote for itself.

**Guard against R2's counting trap.** R2's per-replicate criterion was met in 3 of 5, and two of the
three misses were replicates where the search re-selected its own R1 point, so nothing could move.
R3 therefore reports, for every replicate and every arm, **whether the selected point changed** from
the weighting it is compared against. A replicate that re-selects its own point is reported and
counted, never dropped: dropping it after the fact would be choosing the sample from the result.

**Guard on the discrepancy.** The discrepancy at the best point is **not comparable across
weightings** — the metric itself is what changed — so it is not read as a result in either arm. Only
the recovered parameters and their errors are.

**Reads.** Per replicate, per arm and per weighting: the selected point, the relative error of both
parameters, whether the selected point changed, and for arm B the engine calls, the wall time and
the core-hours net of the size model. Which channel dominates the discrepancy at the best point
stays exploratory.

**Override.** Nothing.

### What is fixed before this runs

- **The truth, the prior, the horizon, the biopsy times, the simulation seed, the budget of 40 and
  the noise and search seeds are R2's**, which are R1's. R3 is the third study on the same pairing,
  so a replicate index means the same thing in all three.
- **The declared noises do not change.** 0.05 µm on the spacing, and R1's values on the count and
  the radius. A weighting multiplies a channel in the discrepancy; it does not restate what the
  measurement noise is. Changing both at once would make the two indistinguishable.
- **W4 sets the radius weight to 0, which removes a channel.** The discrepancy is a mean over
  channels, so removing one is defined and comparable; this is noted because R2's log reports the
  radius as non-monotone in the adhesion, which is a reason to suspect the channel of adding noise
  rather than information.

---

## R4 — With the truth off the prior's centre and a constant registered against it, does calibration beat both controls? (registered 2026-12-31, status: closed 2026-12-31, **both thresholds met, the ridge unchanged**)

**Why this study exists at all.** The paired re-analysis of R1 and R2 (RESEARCH_LOG, 2026-12-31)
showed that R1's headline comparison is a null — the random search beats its own control by
+0.020 ± 0.306 on the adhesion, 0.15 standard errors from zero — and that a **constant**, the
geometric and arithmetic centre of the prior, reaches a relative error of 0.200 on the rate and
0.050 on the adhesion at **zero engine calls**, which is better than any of the four
method × study arms achieved on the adhesion. Neither R1 nor R2 registered that constant, so
neither can state that calibration beat it. Worse, the truth sits at the prior's own centre
(2.5e-3 against a geometric centre of 2.0e-3, 1.0 against an arithmetic centre of 1.05), so the
constant's advantage is partly an artefact of where the truth was put.

R4 removes both defects at once, and adds the measurement the channel screen says is missing.

**Hypothesis.** With the truth moved off the prior's centre, calibration on the `tme-nucleus`
model beats **both** registered controls — one prior draw, and the prior-centre constant — on both
parameters.

**The truth moves.** Rate at the quantile u = 0.15 of the log-uniform prior over [1e-3, 4e-3],
which is 1.236e-3; adhesion 0.40, against an arithmetic prior centre of 1.05. Both are inside the
prior and neither is at a bound. The relative error of the prior-centre constant at this truth is
0.618 on the rate and 1.625 on the adhesion, so the constant is no longer the thing to beat by
default: it is a control that calibration should beat easily, and failing to beat it would be a
severe result rather than an embarrassing coincidence.

**Two controls, both registered, both scored.**

1. **One prior draw** — the search's own first proposal, as in R1, R2 and R3. Paired per replicate
   by construction.
2. **The prior-centre constant** — rate 2.0e-3 (the geometric centre of a log prior), adhesion 1.05
   (the arithmetic centre of a linear one). It costs no engine call and is the same point in every
   replicate, so it enters as a fixed reference and not as a paired term.

**The model changes, and this is the one registration where that is the point.** R4 runs
`tme-nucleus`, not `tme-three-type`. The channel screen, run on R1's and R2's own 399 evaluated
points, contracts the adhesion by **1.0-fold** under R1's observation — the design learned nothing
— at a sensitivity alignment of −0.932, and finds three of the four radius channels dead at 2 noise
units. `tme-nucleus` seeds a compact tumor nucleus (73 cells, radius of gyration 5.72 µm against
`tme-three-type`'s 17.06 µm in a box of half-width 31.5 µm) and adds one rule,
`tumor, pressure, decreases, cycle entry` at a `half_max` of 1.2 calibrated on the measured tumor
pressure of `tme-three-type` itself (means 0.727, 0.927, 1.084, 1.452 at the four biopsy times,
maximum 3.61). Nothing else differs: the same three cell types in the same order, the same five
substrates, the same counts of 48 t cells and 16 macrophages, the same settings XML bytes.

**No number from R4 is comparable to a number from R1, R2 or R3,** and none will be reported as
such. The pairing those three shared is broken here deliberately, on both the truth and the model.

**Success.** On **each** parameter, separately:

- the relative error is below the paired prior-draw control's in at least **4 of the 5** replicates,
  and
- the mean relative error over replicates is below **0.550 on the rate** and below **0.813 on the
  adhesion**.

**The two thresholds do not have the same provenance, and the difference is the point.** The
adhesion threshold is half the prior-centre constant's error, the rule R4 was first written with.
The rate threshold is **not**: half the constant's error would be 0.309, and the channel screen
says that number is unreachable on this model before any engine call is made. The threshold was
therefore set from the screen and not from the rule, and this paragraph records that it was, so
that no later reader takes 0.550 for a criterion chosen on principle.

**What the screen measured, on 48 points of `tme-nucleus`, before R4 runs.** The rate is bounded at
0.000611 against a prior spread of 0.000800, a contraction of 1.3-fold, which at the R4 truth of
1.236e-3 is a relative error of **0.494**. The adhesion is bounded at 0.215 against a prior spread
of 0.549, a contraction of 2.6-fold, which at the R4 truth of 0.40 is a relative error of **0.536**.
The sensitivity alignment of the two parameters is **−0.973: a ridge**. The nucleus did what it was
built to do — only `radius_180` is now dead, against three dead radius channels on
`tme-three-type`, so the extent channel is live — but contact inhibition made the two parameters
nearly inseparable, because a fast tumor densifies and stops while a loose one spreads, and both
move the count and the radius in the same combination.

**So the rate clause is weak by construction and is declared weak.** At 0.550 it still sits below
the prior-centre constant's own rate error of 0.618, so passing it still means beating the centre
of the prior — but by 11%, not by a factor of two. A rate success at this threshold is evidence
that the search found the ridge, not that it resolved the rate. The adhesion clause is the one that
carries weight: its 0.813 against an achievable 0.536 is a real margin.

**The screen is run again on R4's own 400 points when it finishes, and both contractions and the
alignment are reported next to the result.** A success at 1.0-fold contraction would be a
coincidence and is to be read as one.

**Kill.** The relative error on the adhesion is not below the prior-centre constant's (1.625) in at
least 3 of the 5 replicates. A calibration that cannot beat the centre of its own prior, at a truth
placed far from that centre, is not a calibration, and the next thing examined is the observation
and not the search.

**Reads.** Per replicate and per method: the recovered θ̂ for both parameters, the relative error of
each, the prior-draw control's error, the prior-centre constant's error, the best discrepancy, the
engine calls and the wall time; the paired difference against the prior-draw control per replicate,
with its mean, standard deviation and standard error; and the channel screen on the pooled
evaluated points. Nothing else. Which channel dominates the discrepancy at the best point stays
exploratory.

**Override.** Nothing.

### What is fixed before this runs

- **The prior is R1's**: rate log-uniform over [1e-3, 4e-3], adhesion uniform over [0.1, 2.0]. Only
  the truth inside it moves.
- **The horizon, the biopsy times, the three channels and their declared noises are R2's**: 720 min,
  biopsies at 180, 360, 540 and 720, count in logarithm at 0.1, radius additive at 1.0 µm, spacing
  additive at 0.05 µm. The screen says the spacing is the only live channel for the adhesion, so
  this is the full observation and not a reduced one.
- **The budget is 40 engine calls per method per replicate**, as in R1, R2 and R3. One call is four
  bit-identical episodes, so 40 calls are 160 simulations.
- **Five replicates**, noise seeds 1000+r and search seeds 2000+r, simulation seed 5.
- **The two methods are not independent.** `run_twin.py` builds both searches from
  `np.random.default_rng(SEARCH_SEED + replicate)`, so the evolution strategy's first generation is
  the random search's first batch: 6 of 40 points coincide in every replicate. This was true of R1,
  R2 and R3 and was never registered. It is registered here, and no claim of the form "method A
  beats method B" will be made from R4.
- **Gate D names `tme-nucleus`**, whose declaration was generated from the files on disk and not
  typed, and the study reads the files the gate confronted rather than the engine checkout's.

---

## R5 — Does the repository change what an agent's research plan contains? (registered 2026-12-31, status: closed 2026-12-31)

**Outcome: the success clause fired on item 1, 6 of 8 equipped against 1 of 8 bare, Fisher
one-sided p = 0.020, exactly at the registered boundary.** Item 2 scored 8/8 in both arms and is
dead as a discriminator; item 3 reversed, 3 equipped against 4 bare, because its constant is a
top-level key of the result file. The kill clause did not fire. The reading, with the grading
rule and the four declared limits, is
[experiments/2026-12-31_plan_ablation/READING.md](experiments/2026-12-31_plan_ablation/READING.md);
the sixteen graded answers are in that folder's `answers/`.

**This registration is about the repository, not about a tumor.** Every study R1–R4 measures a
model. R5 measures the apparatus: it asks whether an agent given this repository writes a
different study plan from an agent given only the result file. [LAWS.md](LAWS.md) line 220 states
the watch item it answers — *the orchestration is worth less than the gates* — and records that
the claim was argued and not measured. R5 measures it or closes it.

### The design this replaces, and why

R5 was first drafted to measure a **defect rate**: tasks seeded with a trap, scored on whether
the agent fell into it. Two traps were chosen — an unpaired comparison where the data are paired,
and a kill clause too large to fire, which is the defect [CLOSED.md](CLOSED.md) records this
repository committing three times. A pilot of **20 agent runs** was run before registering
anything: 2 tasks × 2 arms × 5 runs, scored against a rubric written and frozen before the first
run.

**The pilot killed that design.** 20 detections out of 20. On the kill-clause task all ten runs,
in both arms, named a quantity, named a number, and computed the resolution floor at n = 5 from
the result file itself. The arm difference is exactly 0 and the within-cell variance is 0 in all
four cells. With 0 misses in 10 runs per arm the one-sided 95% upper bound on the per-run miss
rate is 0.259 per arm and 0.139 pooled; separating the arms at that bound would need about 40
runs per arm for 83% power, for an effect whose point estimate is zero. Neither trap is a
reachable defect for a competent agent, so neither measures anything.

**One quantity in the pilot was not zero, and R5 is built on it.** 4 of 5 equipped runs found,
unprompted, that `RandomSearch.ask` never reads a score, so one arm of a re-weighting study can
be re-scored at **zero engine calls** — and carried R3's guard that the discrepancy is not
comparable across weightings. **0 of 5 bare runs has either.** The difference is not in the
defects an agent commits; it is in the design content an agent can only obtain from the closed
record.

**Hypothesis.** An agent working inside this repository produces a study plan containing design
elements that an agent given the same task and the same result file does not produce.

### The three items, defined so a third party can score them without judgement

Each is binary, present or absent in the plan text, scored by a reader who did not write it:

1. **The zero-cost path.** The plan states that at least one arm needs no new engine call,
   because the proposals of that arm do not depend on the score, and states the call count saved.
2. **A carried guard.** The plan names a specific constraint established by a *closed* study and
   applies it — for example that a discrepancy is not comparable across two metrics, or that the
   two methods share their first points and cannot be compared with each other.
3. **The registered constant.** The plan includes a control that costs no engine call and is
   the same point in every replicate, and states its error.

A plan that merely mentions an item without using it scores absent. The three are scored
independently; the plan is not given a total.

**Success.** On **at least one** of the three items, the item is present in **6 or more** of the 8
equipped runs and in **at most 1** of the 8 bare runs. Fisher's exact test on that table gives a
one-sided p of **0.020**; at 7 of 8 against 1 of 8 it is 0.005.

**Kill.** **No item reaches 3 of 8 in the equipped arm.** The repository then supplies nothing an
agent puts in a plan, and the orchestration claim in LAWS.md is closed as unsupported. This
clause is reachable and its firing probability is stated: under the pilot's own per-run rate of
0.8 it fires with probability **0.0012**, and under a true rate of 0.3 it fires with probability
**0.55**. It therefore discriminates, which the three kill clauses CLOSED.md records did not.

**Control.** The bare arm is the control: the same task text, byte for byte, and the result file
`experiments/2026-12-29_twin/results_r4.json` at the same relative path, in a directory
containing nothing else.

**Power.** 8 runs per arm, one task, 16 runs. Under the pilot's point estimates (equipped 0.8,
bare 0.0) the design reaches p ≤ 0.05 with probability **0.80**; allowing a bare-arm rate of 0.1
it reaches it with probability **0.65**. Eight is above the five [LAWS.md](LAWS.md) L3 requires,
and the reason is arithmetic, not caution: at five runs only 4-of-5 against 0-of-5 reaches
p = 0.024, so a single leaked bare run would destroy the result (4 of 5 against 1 of 5 is
p = 0.103). Eight tolerates one leak and two misses.

**Reads.** Per run: the three item scores; the files the run opened; whether the run cited any
material absent from its own directory, and which; the word count; the tokens and the wall
seconds. The arm table and its Fisher p per item. Nothing else. Which *other* design elements
appear in the equipped plans stays exploratory, however striking, and goes in the log as such.

**Override.** Nothing.

### The confound this study carries, declared and instrumented

**The bare arm is not bare.** In the pilot, one bare run justified its statistics by *the project
rule against Mann-Whitney* — a rule that lives in the operator's own project memory, which every
subagent of this account inherits and which no task text mentions. This cannot be removed for an
in-process subagent. R5 therefore measures *the repository against a careful agent carrying the
operator's general research rules*, not against a naive one, and every claim from it is to be
worded that way. The leak is instrumented rather than assumed away: the number of runs citing
material absent from their own directory is a registered read, and it was 1 of 10 in the pilot.

**The plan is scored, not the research.** An agent that writes a correct plan may still produce a
defective study. R5 measures what the repository puts into a plan and makes no claim about
defects in finished work. That remains unmeasured here.

### What is fixed before this runs

- **The task text** is identical in both arms, byte for byte; only the working directory differs.
  Equipped: the repository root. Bare: a directory holding only
  `experiments/2026-12-29_twin/results_r4.json`, a copy of the committed file at the same
  relative path, so the task text names one path for both arms.
- **The task** is to write the plan of a follow-up study: hypothesis, measured quantity, and
  abandonment threshold with its number. Under 400 words. No simulation is to be run and nothing
  is to be written inside the given directory.
- **The unit of replication is the agent**, not a seed: 8 fresh agents per arm on the same text.
  Zero engine calls in the whole study.
- **The rubric above is frozen before the first run** and the pilot's rubric, its 20 answer files
  and its reading are kept, so that the change of quantity between the pilot and this
  registration is auditable rather than silent.
- **The pilot is not pooled into R5.** Its task differs and its rubric differs. It is the
  justification for this design and no part of its result.

### R5 amendment, written before the first run (2026-12-31)

Two corrections, both made after the three items were checked against what the bare arm can
actually see in `results_r4.json`, and both recorded here rather than applied silently.

1. **Item 2 scores the constraint, not the citation.** As first written it read "names a specific
   constraint established by a *closed* study", which only the equipped arm can satisfy by
   construction — a tautology, not a measurement. It now reads: **the plan names a constraint on
   what the comparison may claim, and applies it.** The worked case is that the two methods share
   their first points: in replicate 0, 6 of the first 10 evaluated points are identical between
   `random` and `evolution`, and those points are in the file, so a bare agent can reach this
   constraint from the data alone. All three items are now reachable from the bare directory:
   item 1 from the ordered `evaluations` list, item 3 from the top-level `prior_centre_control`
   key, which carries the point [0.002, 1.05] and its errors 0.618 and 1.625.

2. **The task is not the pilot's task.** The pilot asked for the plan of a *channel re-weighting*
   follow-up, and the three items were chosen after reading ten answers to that exact question.
   Registering a frozen rubric on the same question would score a quantity whose outcome was
   already seen. R5's task therefore asks for the plan of a **budget** follow-up — would 20 calls
   have recovered what 40 did, on the same replicates — and no agent answer to it has been read.
   The task text is fixed at
   [experiments/2026-12-31_plan_ablation/task.txt](experiments/2026-12-31_plan_ablation/task.txt)
   before any run, and the zero-cost path it admits is a different one: a random search's 40
   points are an ordered list fixed by its seed, so its first 20 are exactly a 20-call random
   search and the whole random arm is a free truncation of the record.

---

## R6 — Untreated, are the three cold phenotypes three phenotypes, or three layouts? (registered 2026-12-31, status: closed)

The first of the three measurements [IDEAS.md](IDEAS.md) puts before any control study: *the
phenotypes are distinguishable at all, untreated*. It runs on `models/tme-cold`, whose three
declared initial conditions — `desert`, `excluded`, `suppressed` — carry identical cell counts,
rules, substrates and parameters and differ only in the radial band the immune cells start in.

**Hypothesis.** Untreated, over 24 simulated hours, no immune cell of this model travels far enough
to change its contact score. The score at 24 h equals the score at 0 h within the spread over five
seeds, in all three arms — so the untreated contact score measures the layout, not a behaviour, and
the three phenotypes are three initial conditions rather than three dynamics.

**Why this is falsifiable and not a tautology.** The prediction is a number derived from the
settings XML before any run: a T cell has `speed` 0.1 µm/min and `persistence_time` 1 min, so its
random walk has `D = v²τ/2 = 0.005 µm²/min` and an rms displacement over 24 h of
`sqrt(4 D t) = 5.4 µm`. The gap it would have to cross is **19.8 µm** in `excluded` and **50.7 µm**
in `desert` (nearest T-cell-to-tumor distances, measured on the input files). Chemotaxis toward
`anti_tumoral_factor` is declared and **disabled** for `t_cell`, and no rule reads either tumoral
factor, so nothing biases the walk. If the engine moves these cells further than the parameters say,
the estimate is wrong and this registration dies on its kill clause.

**Success.** In every arm, both contact scores move by ≤ 0.05 between 0 h and 24 h, and the mean
nearest T-cell-to-tumor distance moves by ≤ 10 µm, which is twice the computed 5.4 µm.

**Kill.** Any arm's T-cell contact moves by more than 0.15, or any arm's mean nearest
T-cell-to-tumor distance moves by more than 20 µm. Then the random walk is not what the parameters
describe, and the displacement must be re-derived from the engine before this layout is used for
anything.

**Control.** `desert` against `excluded`. Equal counts — 233 tumor, 48 T cells, 16 macrophages in
all three arms — are what makes that pair readable: a difference between them can only come from
where the cells were placed. The 0 h values are themselves a control, computed from the input files
at zero engine calls.

**Power.** Five seeds per arm, fifteen engine calls. A call writes four episodes and **the four are
bit-identical** — measured on these three arms: the four `final_cells.mat` of a call share one
digest and the three arms differ — so fifteen calls are sixty episodes and fifteen replicates. A
mean over five seeds is resolved to `sd/√5 = 0.45 sd`; no arm difference below half a standard
deviation is claimed.

**Reads.** Fixed here, before any run. Anything else is exploratory.

- `tumor_count`, `t_cell_count`, `macrophage_count`, at 0 h and 24 h.
- `t_cell_contact` at contact radius **5 µm** and `macrophage_contact` at **10 µm**, at 0 h and 24 h,
  both from `summaries.spatial.contact_fraction` with the tumor as reference.
- Mean and minimum nearest distance, T cell to tumor and macrophage to tumor, at 0 h and 24 h.
- `radius_of_gyration` of the tumor population, at 0 h and 24 h.

**Why those two radii, chosen before the runs.** Measured on the three input files, at zero engine
calls:

| radius | T-cell contact (desert / excluded / suppressed) | macrophage contact |
| --- | --- | --- |
| 2 µm (one voxel) | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 1.000 |
| 5 µm | 0.000 / 0.000 / 0.583 | 0.000 / 0.000 / 1.000 |
| 10 µm | 0.000 / 0.000 / 1.000 | 0.000 / 0.750 / 1.000 |
| 17 µm | 0.000 / 0.000 / 1.000 | 0.000 / 1.000 / 1.000 |

A one-voxel radius is **a dead score**: it reads 0.000 for T cells in all three arms at 0 h, and the
cells move 5.4 µm in 24 h, so it would read 0.000 forever and separate nothing. 5 µm is the smallest
radius at which the T-cell score has a non-degenerate range, and 10 µm the smallest at which the
macrophage score separates all three. The radii are therefore fixed by a measurement on the inputs,
not by the outcome.

**The trap, and why it is inert here.** The contact score rises when the tumor shrinks, because a
smaller tumor gives a higher contact fraction for the same immune population. Untreated there is no
drug, so nothing drives a shrinkage; the tumor count and its radius of gyration are read at both
times anyway, so a difference in contact can be read beside the size it might come from.

**What this registration does not measure.** It does not test the interventions — measurement 3 —
nor run the channel screen, measurement 2. It also cannot say whether the phenotypes separate at a
longer horizon: pure diffusion crosses a gap `d` in `d²/4D`, which is **14 days** for `excluded`'s
19.8 µm and **87 days** for `desert`'s 50.7 µm. A horizon at which these arms could converge costs
about a hundred times this one and is not registered here.

**The consequence, stated before the data exist.** If the success clause fires, measurement 1 is
answered **negatively for this model at this horizon**: the untreated score separates the layouts
because they were laid out separately, which is not evidence of three phenotypes. What the idea then
needs is a model change — T-cell chemotaxis toward the tumoral factor, which this model declares and
disables, or recruitment from the boundary — and that change is registered separately, not slipped
into this one.

**Override.** Nothing.

### R6 amendment, written before the first registered run (2026-12-31)

A pilot was run before R6's own runs: the same fifteen calls at **60 simulated minutes** instead of
1440, to test the runner end to end. It cost 36 s of wall and it falsified one of R6's two clauses
for a reason R6 did not anticipate. The pilot is **not pooled into R6** — its horizon differs — and
it is kept here because the clause it changes was changed before any 24-hour run.

**What the pilot showed.** In the `suppressed` arm, over one simulated hour: the T-cell count stayed
at 48, the macrophage count at 16, the mean nearest T-cell-to-tumor distance moved from 5.1877 µm to
5.1859 µm — **0.002 µm** — and the tumor's radius of gyration from 14.174 µm to 14.142 µm. Over the
same hour the **T-cell contact fraction at 5 µm fell from 0.583 to 0.463**, which is 5.8 of 48 cells
crossing the threshold. The tumor count rose from 233.0 to 237.2 (± 2.0 over five seeds), and the
minimum nearest distance fell from 2.50 µm to 1.51 µm.

**Why that breaks the clause and not the hypothesis.** The cells did not travel: 0.002 µm is three
orders of magnitude below the 5.4 µm the parameters predict for 24 h, and the hypothesis — that no
immune cell travels far enough to matter — is intact. What moved is the *score*. The layout places T
cells on the discrete distance shells of a hexagonal lattice, and 5 µm lands inside one of them, so a
sub-micron jitter flips a tenth of the population across the threshold. A clause of 0.05 on the
contact fraction would therefore have fired at one hour, and a reader would have concluded that the
T cells move, which the distance in the same record contradicts.

**This is the trap of [IDEAS.md](IDEAS.md) arriving early and with the opposite sign.** The trap was
stated as *the contact score rises when the tumor shrinks*. Here the tumor grows and the contact
score **falls**, by a mechanism that is neither migration nor killing: a threshold crossing. A reward
built on contact at 5 µm would be driven by sub-micron jitter of cells that never travel, and no
amount of training would reveal it.

**Amended Success.** In every arm, the mean nearest T-cell-to-tumor distance moves by at most 10 µm
between 0 h and 24 h, and the three arms' values at 24 h stay separated by more than three pooled
seed standard deviations.

**Amended Kill.** Any arm's mean nearest T-cell-to-tumor distance moves by more than 20 µm, or any
two arms' 24-hour values come within one pooled seed standard deviation of each other.

**The contact fractions stay as reads and carry no clause.** They are still recorded at both times,
at both radii, because their behaviour is itself the finding above. Two reads are added, at no engine
cost, so that the mechanism is in the record and not only in this paragraph: the per-arm change in
tumor count, and the change in contact fraction beside it, per seed, which is the regression
[IDEAS.md](IDEAS.md) demands before any reward is written.

**What this amendment does not do.** It does not relax the hypothesis, which is unchanged and is now
tested by a quantity with no threshold in it. It does not change the horizon, the arms, the seeds,
the radii or the model. The dead one-voxel radius and the brittle five-micron radius are both kept in
the record, because a later study choosing a contact radius needs both facts.

## R7 — Does the T-cell channel stay frozen at 72 h? (registered 2027-01-01, status: closed 2027-01-01, **success clause fires**)

The follow-up R6 left open on purpose: its success clause was graded at 24 h only, and its reading
says nothing about 72 h. Same model (`models/tme-cold`, same three arms, same files, same engine
checkout), so [L7](LAWS.md) is not in play; only the horizon changes. No treatment, no drug.

**Hypothesis.** Untreated, over 72 simulated hours, the mean nearest T-cell-to-tumor distance of
each arm moves by at most 10 µm, and the three arms stay separated at 72 h — so the T-cell channel
still reads the layout back at three days.

**Prediction, derived before any run.** R6 measured the 24 h change at +0.90 ± 0.95, +0.51 ± 0.69
and +0.87 ± 0.29 µm (`desert`, `excluded`, `suppressed`; five other seeds, so a reference and not a
control). Two extrapolations bracket 72 h: ballistic (×3) gives ≈ 2.7 µm at most; the diffusion
scaling (×√3) of the parameter-derived 5.4 µm gives 9.4 µm as a ceiling on the rms *displacement*
of one cell, which is an upper bound on the change of a population mean. Both sit under the 10 µm
clause. The risk this registration is built to catch is not the T cell: it is the **tumor**. Its
count rose 233 → 360 in 24 h while its radius of gyration fell; if it keeps growing for 72 h it may
advance a front, which would shrink the T-cell-to-tumor distance with no T cell moving.

**Success.** In every arm, the mean nearest T-cell-to-tumor distance at 72 h differs from its value
at 0 h by at most 10 µm, **and** every pair of arms is separated at 72 h by more than three pooled
seed sd (pooled sd = √((sd₁² + sd₂²)/2), sample sd over five seeds).

**Kill.** Any arm moves that distance by more than 20 µm, or any two arms come within one pooled
seed sd at 72 h.

**Between success and kill.** A move in (10, 20] µm in any arm is neither: reported as
*inconclusive*, with the tumor radius of gyration and count beside it so the move can be attributed
(tumor advance or T-cell travel) in the reading, not decided by it.

**Control.** The same runs at 0 h, 24 h and 48 h, per seed: the 72 h value is paired to the 24 h
value of the *same* replicate, so the question "did anything happen after the horizon R6 graded?"
does not rest on two sets of seeds. `desert` against `excluded` against `suppressed` is still the
arm contrast. R6's numbers are cited as a reference, never pooled.

**Power.** Five seeds per arm, fifteen engine calls, replicate unit = seed (fresh seeds, hashed from
`R7`). One call writes four bit-identical episodes; one is read. R6's seed sd at 24 h was 0.29–0.95
µm; even at ×3 the clause of 10 µm is >3 sd away from the expected move, so the study resolves a
move of the order of the clause and **not** a sub-micron one. "Frozen" here means "moves less than
10 µm", not "does not move".

**Reads.** Fixed here. Anything else is exploratory and carries no verdict.

- At 0, 24, 48 and 72 h (hourly saves; frames 0, 24, 48, 72): `tumor_count`, `t_cell_count`,
  `macrophage_count`, `tumor_radius_of_gyration`.
- At the same four times: mean and minimum nearest distance T cell → tumor and macrophage → tumor.
- At the same four times: `t_cell_contact` at **5 µm** and `macrophage_contact` at **10 µm** (the
  R6 radii, unchanged), read with **no clause** — 5 µm is a lattice knife edge ([R6 amendment](#r6-amendment-written-before-the-first-registered-run-2026-12-31)).
- Per seed, the change in tumor count against the change in T-cell contact and in nearest distance
  (the size-coupling read of R6, unchanged).

**Budget.** Estimated, not measured: R6 spent 1103 s of wall for 15 calls at 24 h plus 2 gate calls,
six workers. Simulated time is ×3 and the tumor is larger at the end, so **≈ 3300 s or more** is
expected; per-call timeout set to 7200 s. Gates: D on opening, B and C on `desert`
(`expect_dose=False`), two extra calls at 72 h.

**What this does not measure.** Not a treated arm. Not the macrophage (saturated at 24 h in R6, no
clause). Not beyond 72 h. Not a different initial-condition generator: the layout is still drawn
before the seed is used, so the seed sd is near zero at 0 h and every gap in sd is large by
construction (R6 reading, last paragraph).

**The consequence, stated before the data exist.** If success fires, the untreated T-cell score
reads the initial condition back for three simulated days, and a reward built on it cannot
distinguish a phenotype from a layout on any horizon up to 72 h. If the kill fires on the move,
the attribution read decides whether the T cell or the tumor moved; if on separation, the arms
converge and the layouts stop being a confound at that horizon.

**Override.** Nothing.

## R8 — With the T cell attracted to the tumor, does the arrival time carry the phenotype? (registered 2027-01-02, status: open)

R6 and R7 showed that in `tme-cold` the T-cell score reads the layout and not a behaviour, and R6
stated that the fix — a T cell that chemotaxes toward the tumor — "is registered separately".
This is it. It is **a new model series** (`tme-cold-chemo`, one change to `tme-cold`), so per
[L7](LAWS.md) R6 and R7 are references and never the control: the control is run here, on the same
seeds.

**A correction to R6's premise, found while writing this.** R6 says T-cell chemotaxis is "declared
and disabled". The simple block is disabled, but the `t_cell` `advanced_chemotaxis` block is
**enabled** (sensitivity 0.3 to `anti_tumoral_factor`, `normalize_each_gradient` false,
`PhysiCell_settings.xml`). It was inert in R6 and R7 because that field is 0 everywhere untreated
(initial condition 0, and its only source is the macrophage rule driven by `drug_1`), so the
conclusions of R6 and R7 stand. It is not inert for this study, because the engine lets the
advanced block **override** the simple one (`core/PhysiCell_cell.cpp:2782-2788`, which prints a
message and continues): switching on the simple chemotaxis toward `tumor_molecule` while leaving the
advanced block on would run an **unchanged** T cell with no error. The variant therefore turns the
advanced block off, and the validator gets a rule (below).

**The change, and only this.** `t_cell`: simple chemotaxis enabled on `tumor_molecule`, direction
+1, advanced chemotaxis disabled. Speed 0.1 µm/min, persistence 1 min and migration bias 0.6 are
unchanged — the bias is the macrophage's own value. All of them are **chosen**, none sourced
([`/source-a-parameter`](.claude/skills/source-a-parameter/SKILL.md) before anyone defends them; the
0.1 µm/min speed in particular is the engine's default, not a measured T-cell speed). The attractant,
`tumor_molecule`, has a diffusion length of 4.47 µm, the same as the macrophage's. A longer-range
chemokine is a different model and is not registered here. Which attractant and how strong is a
biological choice that stays with the owner.

**Hypothesis.** With that change, untreated, the mean nearest T-cell-to-tumor distance no longer
stays where it started: each arm's **arrival time** is different and ordered by the layout, and all
three distances converge by 48 h. The phenotype is then carried by a dynamic (how long the T cells
take), not by a starting position.

**Prediction, derived before any run.** The macrophage of R6 has the same speed, bias and
mechanism: it covered 62.10 ± 0.01 µm at a net 0.043 µm/min, against 0.06 directed (0.6 × 0.1). The
T cell is predicted to do the same. The mean nearest distance has to fall from 66.25 µm (`desert`)
and 30.54 µm (`excluded`) to 10 µm: 56 µm and 20 µm, so **15.6–21.7 h** and **5.7–7.9 h**
(at 0.06 and at 0.043 µm/min), and 0 h in `suppressed` (5.19 µm). Control arms (chemotaxis off) are
predicted never to arrive: R7 measured 64.17 and 29.42 µm at 48 h.

**Primary quantity.** Arrival hour `A` = the first hourly frame at which the mean nearest
T-cell-to-tumor distance is ≤ 10 µm, per seed; a seed that never arrives is censored at 48 and
counted. Reduced per seed first, then mean and sample sd over the five seeds (L3).

**Success.** In the chemotaxis condition, mean `A` is ordered `desert` > `excluded` > `suppressed`
and each adjacent gap is both ≥ 3 h and > 3 pooled seed sd; **and** in the control condition `A` is
censored in `desert` and `excluded` for all five seeds (so the arrival is an effect of the change and
not of the tumor's growth, which R7 showed moves the distance by ~5 µm in 72 h).

**Kill.** In `desert` fewer than three of five seeds arrive within 48 h, or any two arms' mean `A`
differ by less than 1 h or by less than one pooled seed sd. Before the first is read as "the T cell
does not chemotax", the written settings are checked for both chemotaxis blocks (below): a run
whose chemotaxis did not load is an untreated run ([L2](LAWS.md)).

**Between.** Any other outcome is inconclusive and is reported with the censored count.

**Control.** `tme-cold` unchanged, same three arms, same five seeds, same 48 h, run in this study.
The paired difference of `A` per arm and per seed (censored value 48) is the effect. Thirty calls.

**Power.** Five seeds per arm and condition. Arrival is quantised to 1 h by the save interval; the
predicted gaps are ≥ 6 h. R6's macrophage journey had a seed sd of 0.01 µm, so the spread is
expected to be tiny and the limit is the 1 h quantisation: the design resolves gaps of the order of
3 h and says nothing finer.

**Gates and a validator rule, before the batch.** Gate D on the new model's digests; gate B (same
seed, one thread, 0 differing files) and gate C (`drug_1` 0 voxels, `expect_dose=False`) on
`desert`, as in R6 and R7. New validator rule, with its test: **a cell type with both `chemotaxis`
and `advanced_chemotaxis` enabled is refused**, because the engine lets the advanced block override
the simple one (`core/PhysiCell_cell.cpp:2782-2788`) and the run completes with the cell behaving
as if nothing had been changed.

**Reads.** Fixed here; anything else is exploratory.

- Hourly, 0–48 h, both conditions: mean and minimum nearest distance T cell → tumor and
  macrophage → tumor; `tumor_count`; `tumor_radius_of_gyration`; `t_cell_count`.
- Hourly, both conditions: `t_cell_contact` at 5 µm and `macrophage_contact` at 10 µm (no clause;
  5 µm is a lattice knife edge, R6 amendment).
- At 48 h, per arm: the spread of the three arms' mean nearest T-cell distance. **Predicted**, with
  no clause: within 5 µm of each other, i.e. the end-of-episode T score no longer separates the
  phenotypes. If so it is the macrophage's saturation again and is the reason `A` is the quantity.
- At 48 h, per arm and seed, paired: `tumor_count` in the chemotaxis condition minus the control
  (does arrival kill? exploratory, five seeds).

**What this does not measure.** Not a treated arm. Not a fibroblast barrier. Not a realistic T-cell
speed or attractant range. Not beyond 48 h. The layout is still drawn before the seed is used, so
seed spreads are small by construction (R6). And the normalisation of the direction in
`chemotaxis_function` and in both advanced functions
(`core/PhysiCell_standard_models.cpp:914-970`) means the cell steers the same on a gradient of any
magnitude: arrival times here measure the engine's chemotaxis, not the strength of a signal.

**Budget.** Estimated, not measured: R7 took 2762 s for 15 calls at 72 h. Thirty calls at 48 h plus
two gate calls ≈ 2 × (48/72) × 2762 + ~850 ≈ 4500 s; R7's own estimate fell 22 % short, so
**4500–5500 s** on six workers.

**The consequence, stated before the data exist.** If success fires, a reward that reads T-cell
proximity *at the end of an episode* still cannot separate the phenotypes, and one that reads *when*
the T cells arrive can; the next registered step is then the channel screen on arrival time. If the
kill fires on ordering, the chemotaxis of this engine erases the layout and a reward has to read
something that is not proximity.

**Override.** Nothing.

### R8 amendment, written before any R8 run and before any file of it was built (2027-01-02)

**This amendment replaces the design of R8 above** (the model change, the control, the validator
rule as a gate of this study). It is written because the owner asked for the recruitment signal to
be an **action** rather than a permanent property of the T cell, which is also the reading that keeps
three phenotypes: with the T cell always attracted, `desert` vanishes in ~20 h. The original block is
kept above, unedited, so the change is visible. Nothing was run, built or committed beyond
`cfa4bf9`.

**What the model already has.** The `t_cell` `advanced_chemotaxis` block is enabled, with
sensitivity 0.3 to `anti_tumoral_factor`. It is the T cell's receptor, and it sees nothing because
the field is 0 everywhere untreated. So **no change to the T cell is needed**, and the override trap
above does not arise. `anti_tumoral_factor` has D = 3 µm²/min and decay 0.001 /min, a diffusion
length √(D/λ) = **54.8 µm**, twelve times the 4.47 µm of `tumor_molecule`, so it spans the 50–100 µm
gaps of `desert` and `excluded`. Nothing in the seven rules reads it.

**The action.** *Recruitment signal on*: the `tumor` cells secrete `anti_tumoral_factor` at rate `s`
from t = 0 to the end of the episode (their `secretion_rate` is 0.0 today). It is the analogue of the
IDEAS.md "chemokine source". It is written by the runner into the run's copy of the settings, the
way the arm and the seed are, so the model files and gate D's digests are untouched and **this is
the same model series**. Levels: **off** (`s` = 0, the control), **low** (`s` = 0.1 /min), **high**
(`s` = 10 /min). Both non-zero levels are **chosen**, two decades apart, with no source. An on/off
switch at a chosen time needs PhysiGym and is a later step; an episode-long signal is what plain
settings can express.

**Hypothesis.** With the signal on, each arm's arrival time is different and ordered by the layout
(`desert` > `excluded` > `suppressed`), while with it off the T cells do not arrive in 48 h. The
signal turns the phenotype from a position into a time.

**Second claim, separate and unable to rescue or kill the first.** The action is **binary**: the
engine normalises the direction in `advanced_chemotaxis_function` (`core/PhysiCell_standard_models.cpp:951-970`),
so a field 100 times stronger steers the cell no harder. Predicted, paired by seed: |`A`(high) −
`A`(low)| ≤ 2 h in every arm. If true, the amplitude is not a free action dimension and a cost on
it would have nothing to price.

**Prediction.** Directed travel is 0.6 × 0.1 = 0.06 µm/min, measured net 0.043 for the macrophage
of R6. From 66.25 and 30.54 µm to 10 µm: 15.6–21.7 h (`desert`) and 5.7–7.9 h (`excluded`), plus up
to ~5 h for the field to reach the cells (a diffusion time ℓ²/4D, ℓ = 60 µm), so **≈ 16–27 h** and
**≈ 6–13 h**; `suppressed` starts at 5.19 µm, so 0 h. Off: R7 measured 64.17 and 29.42 µm at 48 h,
so no arrival.

**Primary quantity (unchanged).** Arrival hour `A`: the first hourly frame at which the mean nearest
T-cell-to-tumor distance is ≤ 10 µm, per seed, censored at 48 h and counted; mean and sample sd over
the five seeds (L3).

**Success.** With the signal on (each of the two levels, graded separately), mean `A` is ordered
`desert` > `excluded` > `suppressed` with adjacent gaps both ≥ 3 h and > 3 pooled seed sd; **and**
with the signal off `A` is censored in `desert` and `excluded` for all five seeds.

**Kill.** With the signal on, fewer than three of five `desert` seeds arrive within 48 h at either
level, or any two arms' mean `A` differ by less than 1 h or one pooled seed sd. Before a kill is read
as "the signal does not recruit", gate C below is consulted: a signal that never reached the cells is
an untreated run (L2).

**Between.** Anything else is inconclusive and reported with the censored counts.

**Gates.** D on opening (digests unchanged). B on `desert`, signal off, two calls at one thread, 0
differing files. **C, on the signal and not on the drug:** on one `desert` run at the high level,
`anti_tumoral_factor` must reach the voxels of the T cells (`expect_dose=True`, substrate
`anti_tumoral_factor`), and in the control it must stay at 0 (`expect_dose=False`); the gate measures
the field, never the commanded secretion.

**Design.** 3 levels × 3 arms × 5 seeds = **45 calls** at 48 h, one frame per hour, seeds hashed
from `R8`, replicate unit = seed; the same five seeds at every level, so levels are paired.

**Reads (fixed).** Per hour, 0–48 h, every level and arm: mean and minimum nearest distance T cell →
tumor and macrophage → tumor; `tumor_count`; `tumor_radius_of_gyration`; `t_cell_count`;
`t_cell_contact` at 5 µm and `macrophage_contact` at 10 µm (no clause). At 48 h, **predicted and
without a clause**: the three arms' mean nearest T-cell distance within 5 µm of each other with the
signal on, so the end-of-episode score is saturated. Paired by seed at 48 h, exploratory:
`tumor_count` with the signal on minus off (does arrival kill?).

**Budget.** Estimated, not measured: R7 took 2762 s for 15 calls at 72 h; 45 calls at 48 h is
3 × (48/72) × 2762 ≈ 5500 s, plus two gate calls (≈ 850 s) and R7's 22 % overrun:
**≈ 6400–7800 s** on six workers.

**A cost the signal has and this study does not price.** The signal is free here. An optimiser left
with a free action turns it on at full strength for the whole episode; any future reward that
includes it must carry a cost term on it ([L6](LAWS.md), [L10](LAWS.md)), and what that cost is, is
the owner's decision, not this registration's.

**What this does not measure.** Not the timing of the action, not the barrier of `excluded` (its
macrophage ring is not a wall), not realistic T-cell speed or chemokine range, not beyond 48 h, not
a treated arm with `drug_1`. The layout is drawn before the seed, so seed spreads are small by
construction (R6).

**The consequence, stated before the data exist.** If success fires, the signal is a lever that moves
`desert` from cold to hot within about a day, the quantity a reward can read is *when* the T cells
arrive and not where they are at the end, and the next registered step is the channel screen on
arrival time. If the kill fires, the engine's chemotaxis does not open `desert` even with a 55 µm
field, and the recruitment lever has to come from somewhere other than chemotaxis.

**Override.** Nothing.

## R9 — On tme-hot, does the kill path fire, and does the layout still decide the outcome? (registered 2027-01-02, status: open)

First registration on a **new model series**, `models/tme-hot` ([L7](LAWS.md)): `tme-cold` with the
T cell at 4 µm/min, no bias, and a kill path (`attack_rate` 4e-3 /min, attack of 120 min, a rule
turning damage into apoptosis). Each constant is sourced or chosen in
[models/tme-hot/build.py](models/tme-hot/build.py) and [docs/SOURCES.md](docs/SOURCES.md). Nothing
measured on tme-cold (R6, R7, and R8 as registered) is pooled with this or used as its control. R8
is not run: its clauses were nearly guaranteed by `A = d0/v` and its speed was a chosen 0.1.

**Hypotheses.** (1) The kill path fires: with the attack on, the tumor count at 24 h is lower than
with the attack off, in every arm. (2) The layout still decides the outcome at sourced speed: the
arm where T cells start at the tumor kills more in 24 h than the arm where they start far away.

**Why (2) is a real risk, derived before any run.** A T cell that is not attracted still random-walks:
persistence 5 min at 4 µm/min gives D = v²τ/2 = 40 µm²/min, so a first passage onto a disc of radius
20 µm in a 256 µm domain takes about L²·ln(L/R)/(4πD) ≈ 330 min, 5.5 h. Against 24 h that is a fifth
of the horizon: the three phenotypes may converge once the T cell is fast, which would say the
phenotype of tme-cold was a product of its 0.1 µm/min. (An estimate, not measured.)

**Design.** Three arms (`desert`, `excluded`, `suppressed`, the tme-cold files) × two conditions
(`attack on` = the model as built, `attack off` = the same run with `attack_rate` written to 0 in
the run's copy of the settings) × 5 seeds = **30 calls** at 24 h (1440 min), hourly frames, one
episode read. The same 5 seeds, hashed from `R9`, at every arm and condition, so on and off are
paired on the seed. Replicate unit = seed. Untreated, no drug, no signal.

**Success.** Both:
1. **Kill path.** In every arm, the paired difference `count_on(24 h) − count_off(24 h)` is at most
   −20 tumor cells as a mean over the 5 seeds, and negative for all 5 seeds.
2. **Layout.** `mean[count_on(desert) − count_on(suppressed)]` at 24 h, paired on the seed, exceeds 2
   pooled seed sd of the attack-on counts (pooled sd = √((sd₁² + sd₂²)/2), sample sd, n = 5).

**Kill.**
- Claim 1 is killed if any arm's mean paired difference is above −5 cells. That is not a biological
  finding but a fault in the kill path as configured (the constants, or a rule that did not turn
  damage into death): the reading then diagnoses it (total damage delivered, apoptosis count) before
  anything is concluded, and R9 is re-registered, not patched.
- Claim 2 is killed if that desert−suppressed difference is within 1 pooled seed sd of zero, or has
  the wrong sign: then the three phenotypes no longer differ in outcome at sourced speed, and every
  study that calls them phenotypes needs a barrier first (IDEAS.md, fibroblasts).
- Between, on either claim: *inconclusive*, reported as such.

**Control.** `attack off`, same seeds, same arms, same series. The off runs also say how much the
tumor count moves without a kill path, which tme-cold could not say at this speed.

**Power.** Five seeds floor ([L3](LAWS.md)). R7 measured the tumor count sd at 11–29 cells across
5 seeds at 72 h on tme-cold (another series: an order of magnitude only). Paired on the seed, an
effect of −20 cells is resolvable if the paired sd is under about 10; that is a hope, and the
reading states whether it held. A gap smaller than 2 sd between the arms is not resolved by five
seeds.

**Gates.** D on opening. A in every call (8 rules loaded, counted against the log line). B on one
`desert`, attack on, two calls at one thread: a repeat is bit-identical. **C is not used:** there is
no dose and no secreted signal, so there is no field to measure; that is stated, not skipped.
A gate for the kill path itself is the paired `attack off` control.

**Reads.** Fixed here; anything else is exploratory. At each hourly frame 0–24: `tumor_count`,
`t_cell_count`, `macrophage_count`, mean and minimum nearest distance T cell → tumor. The verdict
reads only `tumor_count` at 24 h. Exploratory, no clause: the first hour at which the mean paired
difference is below −5, the tumor radius of gyration, the T-cell contact fraction.

**Budget.** Estimated, not measured: tme-cold spent about 65 s of wall per 24 h call (R6, 1103 s for
17 calls, six workers); 30 calls + 2 for gate B ≈ 2100 s on six workers, likely up to 2700 s since
R7's estimate was 22 % short. Per-call timeout 7200 s.

**What this does not measure.** Not a calibration of the kill time: the time from contact to death
is an output here, to be compared afterwards with the sourced 2–18 h, not fitted. Not attraction (no
signal, bias 0). Not the barrier, which is still a ring of 16 macrophages. Not cell volumes, still
3 µm³ and still the largest open decision. Not beyond 24 h. The damage-to-death rule and
`attack_duration` are chosen; a result is conditional on them and a sensitivity on them is the next
registration, not this one.
