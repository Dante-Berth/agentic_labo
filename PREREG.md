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
