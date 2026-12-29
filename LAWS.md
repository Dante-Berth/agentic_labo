# Laws

Generalizations bought with evidence. The cheapest gate in the repository: read these ten
before proposing anything, and most proposals stop here.

A law states what was measured, where, and what it forbids. A law that contradicts a logged
result is a bug in the law, not in the result — the
[precedence ladder](CLAUDE.md#precedence-ladder) puts the log first.

Laws marked **imported** were bought in the PhD repository (`~/Documents/Git/phd`) and are
restated here with their source. They are not re-derived; they are also not weakened.

---

## L1 — A speedup counts only if the results match the reference

Write the correctness check before you time anything. Bit-identity for a change that should not
alter the trajectory (`make verify`, field diff at 5e-14; `make verify-mech`, expected diff
0.000e+00); a paired-seed study on the model's own outcome for a change that legitimately alters
it (a larger `dt_diffusion`, `cn_adi`, `exp_strang`, `LOD_RECIPROCAL`).

**Evidence (imported).** The fork reaches 4.0x on the thesis model and 3.05x geometric mean over
17 upstream sample projects — but a fibre-mechanics project gains 1.0x, and `dt_diffusion` 0.05
was only accepted after 160 paired seeds showed no detected shift. Skill
`/accelerate-physicell-model`; PhD `BENCHMARKS.md`, `exploration/perf_bench/REPORT.md`.

**Forbids.** Reporting a factor without the check that passed, the thread count and n. Reusing a
factor measured on another model.

---

## L2 — A run whose rules did not load is an untreated run

PhysiCell loads a rules file from a path relative to the working directory and says nothing when
it finds none. The log line `Adding rule for X cells` is the only evidence. Without it every
treated arm silently becomes its own control, and the whole experiment reads as "treatment does
nothing".

**Evidence (imported).** Found in the PhD repository; it had already corrupted runs before it was
found. Memory note `cell-rules-load-silently-empty`.

**Forbids.** Starting a batch without the gate. This is the first of the three gates in
[docs/PROTOCOL.md](docs/PROTOCOL.md) and it is not optional.

---

## L3 — Five replicates, mean ± sd, computed in that order

A stochastic model answers differently every run: cell positions, division, death, and any
sampling in whatever drives it. One run is an anecdote, and two cannot separate an effect from
the spread. **Five replicates** is the rule, and what makes a number reportable is the method
below, not the tool that drew it. Every reported quantity carries **n**, its **unit** and **±1
standard deviation**, in every medium — plot, table, report, log entry, tool output. Every curve
carries a ±1 sd band.

**State the replicate unit**, because it is not always the seed: it may be the seed, the initial
condition, the fitted parameter set or the trained policy. Replicates differ in that unit and in
nothing else.

**How to compute it.** The order is what the law is about.

1. **Reduce one replicate to one number first.** Whatever the quantity is — a final count, an
   area under a curve, a return — compute it inside a single run, then move on. Never pool the
   cells, voxels or steps of several runs into one sample: they are correlated, they inflate n
   for free, and the sd that comes out describes the model's internal noise, not the spread
   between runs.
2. **Aggregate across replicates, and only across replicates.** n is the number of replicates.
   Mean over them; sample standard deviation over them (divide by n − 1, not n).
3. **Report ±1 sd, and say so.** A standard error is 2.2x smaller at n = 5; the two must never be
   printed with the same symbol. If an interval is given instead, name it.
4. **For a curve, align before averaging.** The replicates must be on the same grid (the same
   output times, the same step index). Mean and sd are computed per grid point across replicates,
   and the band is drawn from that sd — never by smoothing one run.
5. **For a comparison, pair the replicate unit.** The same five units on both arms, one
   difference per unit, then the mean and sd of the **differences**. A paired spread is usually
   far smaller than either arm's own, and an unpaired comparison throws that away.

**Evidence.** Two six-replicate studies re-analysed at five reached the same conclusions, so five
is where a conclusion stopped moving on models of this size; below five the sd is itself unstable.

**Forbids.** A gate declared passed from one run. A mean with no sd and no n. A curve with no
band. n inflated by counting cells, frames or steps as replicates. A standard error reported as
an sd. Replicates that differ in more than the one stated unit.

---

## L4 — A calibration point is not a calibration

Three biopsies cannot identify the parameters of an agent-based model. An optimiser will still
return an optimum, and that optimum hides the non-identifiability instead of reporting it.
Report the posterior, or name the parameter that the data do not constrain.

**Evidence.** Argued, not yet measured here — this is the law the repository exists to buy.
The PhD repository already recorded the premise (`idea_research/README.md`: about three volumes
per patient cannot identify PhysiCell parameters, and an ODE would fit just as well). The
measurement that turns this into a bought law is the synthetic twin of
[NEXT.md](NEXT.md) step 4. Until that run exists, cite this law as a design rule, not as
evidence.

**Forbids.** Passing a single calibrated point to a training run without reporting the posterior
contraction against the prior. An unidentified parameter fixed at its optimum is a silent
confound in every result downstream.

---

## L5 — Execution is not validation

A model that compiles and runs is not a model that is right. A simulation that produces a figure
is not a simulation that reproduces the data.

**Evidence.** Stated upstream by `marcorusc/agentic_system_for_modelling`, whose README refuses
to treat "successful execution as biological validation", and adopted here because the execution
layer this repository adds is exactly what makes the mistake easy. See
[docs/UPSTREAM.md](docs/UPSTREAM.md).

**Forbids.** Reporting "the model runs" as a step of the protocol. A stage advances on a gate,
never on a successful build.

---

## L6 — Never weaken the cost term of an objective

An objective is fixed before the runs and not touched afterwards. A global scale is allowed,
because it keeps the balance between terms; reweighting one term is not. Reweighting the cost term
in particular manufactures the result, because the cost term is what makes the objective hard.

**Evidence (imported, one instance).** The PhD owner's standing decision on the drug penalty: the
dose term is volume-weighted, so a uniform action is charged 15.9x more than an aimed one for the
same commanded dose — loosening the penalty would delete exactly the effect under study. Memory
note `never-weaken-the-drug-penalty`.

**Forbids.** Any change to an objective's weights or shape after a run has been seen, without the
owner's approval. For the PhD's model specifically, `w_dose` and the reward formula are frozen,
here and in anything this repository drives.

---

## L7 — Results of one model series stay in that series

A number measured on one model is not a comparison for another. Changing a cell volume, a domain
size or a rule makes a new series, and the old numbers do not transfer into it.

**Evidence (imported).** The PhD repository ruled this after sweeps with four differing
hyperparameters were read as an action-space effect, and a chemotaxis difference alone reproduced
a whole -92-unit collapse. Memory notes `uniform-action-sweeps-confounded`,
`chemotaxis-confounds-the-action-ablation`, `lot6-replaces-all-sweeps`.

**Forbids.** Repairing an old series with new runs. Mixing series in one table. A comparison
table whose rows differ in more than the one factor under test.

---

## L8 — A spatial model needs a spatial summary

Calibrating an agent-based model on scalar volume throws away what the agent-based model is for,
and an ODE then fits the same data at a fraction of the cost. If the only summary is a count, the
ABM adds nothing checkable.

**Evidence (imported, partial).** In the PhD, aiming the drug at M2 macrophages controls the
tumor at 1/6 of the dose of a uniform disc, and the aimed disc is 8x more dose-efficient over
50 h. Neither effect is visible in a total count. The distance between generated and real initial
conditions, 1.27 against a 0.19 null, is also a spatial statistic. Memory notes
`m2-aiming-controls-at-one-sixth-the-dose`, `aimed-disc-is-8x-more-dose-efficient`,
`shift-has-a-measured-magnitude`.

**Forbids.** A calibration objective made only of counts, unless the registration says why and a
scalar-only arm is reported beside it.

---

## L9 — The physical scales decide what an intervention can do

Before attributing an effect to a policy, an action space or a model mechanism, verify that the
geometry and the transport scales permit it. Compare the domain size, the voxel size, the
diffusion length √(D/λ), the interaction radius and the distance the intervention must cross. If
the mechanism cannot reach, the experiment deletes the question instead of answering it.

**Evidence (imported, one instance).** In the PhD, D = 0.3 gives a diffusion length of 2.45 µm in
a 64 µm domain — below the injection radius, so the value is forced, not a compromise. Raising D
deletes aiming in 6 of 6 seeds. Memory note `domain-is-64um-so-any-drug-diffusion-homogenises`.

**Forbids.** Reporting a spatial result without the scales it depends on beside it: the domain,
the voxel, and the diffusion or interaction length of whatever carries the effect.

---

## L10 — An advantage in return is not an advantage until the cost is matched

Any objective of the form *benefit − cost of acting* pays for doing nothing. An arm that simply
acts less therefore collects return without achieving anything, and mean return ± sd cannot tell
that apart from a real improvement. Before an arm is called better: decompose the return into its
benefit term and its cost term, re-evaluate at matched mean cumulative cost (within 10%), and
report how much of the difference the cost term alone explains.

**Evidence.** Two independent sources. In the PhD the reward is optimal at commanded dose 0 while
dose 0.4 cures, and the dose penalty is volume-weighted, so the uniform action is charged 15.9×
for the same commanded dose (memory notes `dose-penalty-is-volume-weighted`,
`uniform-policies-dose-low-and-open-loop`: measured commanded dose 0.14–0.20, flat in time and in
tumor size). In robotics, broad randomisation is known to produce conservative, low-amplitude
actions with little robustness gain ([arXiv:2011.02404](https://arxiv.org/abs/2011.02404),
[docs/PRIOR_ART.md](docs/PRIOR_ART.md) §2).

**Forbids.** Claiming robustness, generalisation or a calibration benefit from mean return alone.
The remedy is never to weaken the cost term ([L6](#l6--never-weaken-the-cost-term-of-an-objective))
— it is to report the decomposition.

---

## Not laws (deliberately)

Watchlist. One result is a verdict; a pattern across two independent closures becomes a law.

- **A learned dynamics model cannot be trusted to rank policies.** One reading so far: CellTRIP
  (bioRxiv 2025.11.21.689815) has no action space, no calibrated time and no out-of-distribution
  evaluation, so a policy trained in it would be unfalsifiable. That is an absence of evidence,
  not evidence of failure. The measurement is phase 2 of [NEXT.md](NEXT.md): PhysiCell as oracle,
  return against the number of training trajectories.
- **The orchestration is worth less than the gates.** Suspected from the upstream survey: the
  agentic system that exists has the orchestration and no benchmark of it. Needs the ablation of
  [docs/PROTOCOL.md](docs/PROTOCOL.md) (tasks run with and without the reviewer and the hooks)
  before it is anything more than a suspicion.
- **ABM only, no learned surrogate for training.** Decided in the PhD on 2026-12-08 and in force
  there. Here it is deliberately reopened as a question with PhysiCell as the oracle, which is
  why it is not a law in this repository. Keep the two settings separate and never import a
  conclusion from one into the other.
