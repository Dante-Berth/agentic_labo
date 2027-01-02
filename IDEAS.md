# IDEAS.md — the register of what is not yet in force

Append-only, like the log.

## Why this file exists

The repository had nowhere to put an idea. `NEXT.md` holds the plans **in force, and only those**.
`PREREG.md` holds criteria written before data exist. `CLOSED.md` holds what was killed. An idea
that is neither a plan, nor a registration, nor dead had no home, so it lived in a conversation and
was lost with it, or it was promoted straight into `NEXT.md` and inflated the plan.

An entry here is a claim that has **not** been paid for. Nothing in this file may be cited as a
result, and nothing here is a commitment to do the work.

## The one exit rule

An idea leaves this file by becoming exactly one of:

- a numbered step in `NEXT.md` — it is now a plan in force;
- a `## R<n>` section in `PREREG.md` — it is now a criterion registered before the data;
- a row in `CLOSED.md` — it is dead, with the reason.

It is **never deleted and never edited away**. When it leaves, the entry gains a `→` line naming
where it went. An idea that has left and then returns gets a new dated entry, not a revision of the
old one, so the register shows how often an idea had to come back.

## The shape of an entry

Each entry says what the idea is, and then **what would have to be true** for it to be worth doing
— stated as something measurable, not as an opinion. An idea with no such line is not ready to be
written down.

---

## 2026-12-30 — A model owned here, on a plain engine template

Today's model is borrowed from the operator's checkout, and that checkout's `main.cpp:49` loops
over four bit-identical episodes. Every engine call therefore buys one measurement and pays for
four simulations. A model owned in `models/`, with its own build recipe on a plain template, would
pay one.

**What would have to be true.** The per-call wall time drops by close to the factor the episode
count predicts — about 88 s to about 22 s on this machine — and the counts and radii of a fixed
seed are *identical*, not merely close, to the borrowed model's first episode. If they are not
identical the two models are not the same model and the speedup is not a speedup.

**What it would unlock.** R1 cost 154 min for 400 calls. The same design would cost about 37 min,
which is the difference between a study per day and a study per afternoon.

---

## 2026-12-30 — Does the recovery failure follow the model or the summary?

R1 recovered a growth rate and actively mis-set an adhesion. The measured reason is the 63 µm box:
the tumor touches the boundary, so its extent saturates and answers the adhesion non-monotonically.
That is a claim about **this model**, and it has only ever been tested on this model.

**What would have to be true.** On a second model with a domain wide enough that the tumor does not
reach the boundary within the horizon, and the same two parameters, the same search recovers the
adhesion. If it still fails, the cause is the summary or the search, not the domain, and the
explanation written into the log on 2026-12-30 is wrong.

**Cost.** A second model, which this register's first idea would supply anyway.

---

## 2026-12-30 — Every result should carry the model it came from

Gate D confronts a declaration with the engine before a run. It does not yet leave a trace: the
`run.json` of a finished call records the engine, not which model was driven. The failure of
2026-12-30 — a closed study naming the wrong model — would still be reconstructible only from
memory.

**What would have to be true.** A `DeclarationReport` written into each run record makes the model
of a result readable without the operator, and a result whose record names no model is refused at
analysis rather than at run time. The check is cheap to state: take any `results.json` in
`experiments/`, and the model name must be recoverable from the file alone.

→ **Left 2026-12-30, and it was marked "in force" while it was not. Corrected 2026-12-31.**
`run_once(..., model=...)` was written and no study ever passed `model=`: all **800** engine calls of
R1, R2 and R3 recorded `"gate D not requested"`, and no result file held a `model` key. The capability
existed, the gate never ran, and this entry asserted the opposite for a day — the same defect the
whole idea exists to prevent, in the register of the idea itself.

**Now in force, and verified on a real call**: `run_twin.py` calls `open_study` once before any engine
time, passes the declaration to every `RunSpec`, records the per-call gate D verdict in each
evaluation, and writes the model block into the result file, so the chain result → model → bytes
closes inside the result. The check the idea asked for is now possible and was run: a gate-check call
printed the three digests confronted, 6 rules found, and `wrote 4 episode(s) per call, as declared`.

What the idea asked for and did **not** get: the declaration's digests are not compared per run. A
study rewrites the settings XML on purpose, so a per-run digest goes red on every call and teaches
its reader to ignore the gate. The digests sit in `model.open_study`, once, on the files the study
starts from. Still open: **refusing** at analysis a result whose record names no model. The name is
now written; nothing yet refuses a file that lacks it.

---

## 2026-12-30 — Should gate D name the microenvironment's conditions, now that it hashes them?

The named fields compare cell types, substrate **names**, a rule count and a cell count, and say
nothing about each substrate's diffusion coefficient, decay rate, initial value or boundary
condition. `[expect.digest]` now **catches** any change to those, because it hashes the file's
bytes. So the detection hole is closed; what is open is the diagnosis.

A digest refusal says that the settings XML moved. It does not say that `drug_1`'s diffusion went up
by two orders of magnitude until the field is uniform and every spatial effect of a dose vanished —
a failure already met elsewhere, and invisible to every name and count.

**What would have to be true.** Named coefficient fields are worth their weight only if the refusal
they produce is one an operator acts on where the digest refusal sent them bisecting, *and* the
declaration does not become a copy of the XML. A declaration that repeats the file it checks checks
nothing. A plausible middle is to declare only the few parameters a study varies, and to say in the
model's README which ones those are and why the others are left to the digest.

---

## 2026-12-30 — The channel weighting, held in reserve for R2

R2's kill clause says that if a local-packing channel does not beat the extent in at least 3 of 5
replicates, the next move is the **weighting** of the three channels, not a fourth channel. The
discrepancy divides each channel by a noise scale, so a channel whose noise was set generously is
quietly down-weighted against one whose noise was set tightly.

**What would have to be true.** Changing only the weights, with the channels and the search fixed,
moves the adhesion error outside the spread over replicates. If the weights do not matter at that
scale, the channel set is the problem and this idea is dead rather than pending.

**Not registered.** This is deliberately not a `PREREG.md` section: registering it before R2 has
run would be registering a criterion for a result that may never be needed.

**R2 ran, and it is needed — with a number.** R2 closed partial on 2026-12-30. The adhesion error
fell (0.466 → 0.161 for evolution, 0.602 → 0.295 for random) and the **rate error nearly doubled**
(0.040 → 0.068 and 0.058 → 0.091). A third channel entering the same unweighted sum necessarily
dilutes the two that were already working, so the trade is now measured rather than suspected. The
"what would have to be true" clause above still stands, and it gains a second half: the weights must
move the adhesion error **without** giving back the rate. That is the criterion an `## R3` would
register.

→ **Left 2026-12-30, registered as [R3](PREREG.md).** The criterion became two thresholds rather
than one combined number, because a single number over two parameters needs a weighting of its own
— the very thing under test. What the entry did not foresee: the study is mostly **free**.
`RandomSearch.ask` never reads a score, so R2's recorded points can be re-scored at any weighting
and give exactly the random search that weighting would have produced; only the evolution arm needs
the engine.

---

## 2026-12-31 — Control of a tumor microenvironment: can a cold tumor be driven hot?

The studies so far ask a **calibration** question: given an observation, recover a parameter. This
idea asks a **control** question on the same engine: given a tumor whose microenvironment is cold —
few effector T cells inside it, or many but stalled at its border — can a sequence of interventions
drive it hot, and can a policy learn to do so without being told which obstacle it faces?

A cold tumor is cold for more than one reason, and that is the whole substance of the problem.
Three causes are separable in an agent-based model:

| Phenotype | What is wrong | What opens it |
|---|---|---|
| **Desert** | no recruitment signal, so T cells never come | a chemokine source, or immunogenic death releasing one |
| **Excluded** | T cells arrive and stop at a physical barrier | degrading the barrier, or removing what maintains it |
| **Suppressed** | T cells are inside but slowed and exhausted beside suppressive macrophages | repolarising the suppressive population |

Each obstacle is opened by a different intervention, and no intervention opens more than one. An
episode that starts from an unknown mix of the three therefore **requires inference**: the policy
must read which obstacle it faces before it can act, which is the only condition under which a
spatial observation can be shown to matter rather than asserted to.

**Why it belongs in this repository and not only in a design note.** A model for this already has a
design note elsewhere, with its cells, its rules and its order of work. What that note does not have
is the step this repository exists for: **before the model is built, measure whether the observation
can see the phenotype at all.** R1 spent 400 engine calls recovering an adhesion that its own
observation contracts 1.0-fold — that is, not at all — and the screen that establishes this takes no
engine calls and was computable from R1's first record. A control study has the same failure mode in
a sharper form: a reward computed from an observation that cannot distinguish desert from excluded
is a reward that teaches nothing, and 10^6 training steps is a far more expensive way to find that
out than 400 calls.

So the order here is inverted on purpose. The screen comes **first**, on untreated runs, and the
model is only built up to the point the screen can be run on it.

**What would have to be true.** Stated as three measurements, in order, each of which can kill the
idea before the next is paid for:

1. **The phenotypes are distinguishable at all, untreated.** Over five replicates of each of the
   three phenotypes, with no intervention, the hot score — whatever summary is chosen for "how many
   effector cells are in contact with tumor" — separates the three by more than the spread over
   replicates. If untreated desert and untreated excluded are within one standard deviation of each
   other, there are not three phenotypes, there is one phenotype with noise, and nothing downstream
   is worth running.
   **Measured, [R6](PREREG.md), 2026-12-31, and the answer splits by cell type.** The T-cell channel
   separates the three arms by 43.6–87.3 pooled seed sd at 24 h, and separates them *because they
   were laid out separately*: the mean nearest T-cell-to-tumor distance moves less than 1 µm over
   the horizon. The macrophage channel separates nothing at 24 h — it reads 0.00 / 0.75 / 1.00 at
   t = 0 and **1.000 in all three arms** at 24 h, because the macrophage chemotaxes 62 µm to the
   tumor. So this measurement does not kill the idea, and it moves the question: the score has to be
   read at a horizon where it is neither frozen nor saturated, and that horizon differs per cell
   type ([reading](experiments/2026-12-31_cold_baseline/READING.md)).
2. **The observation sees the phenotype, and the screen says so in noise units.**
   `explore.identifiability.screen_channels` applies unchanged: the channels are the observables a
   policy would read, the "parameters" are the quantities that set the phenotype (barrier density,
   chemokine source strength, suppressive fraction), and the reading is the information per channel
   per phenotype parameter plus the sensitivity alignment. A channel below 2 noise units for every
   phenotype parameter is decoration in a reward exactly as it is in a discrepancy. **A scalar
   summary that passes this screen defeats the case for images**, and that is a result, not a
   setback: it would say the spatial information is reducible, which is worth knowing before a
   training run and not after one.
3. **The intervention is specific.** Each intervention turns its own phenotype hot and leaves the
   other two within the untreated spread. An intervention that raises the hot score on every
   phenotype is not opening an obstacle; it is a proxy for killing tumor, and the reward would be
   gamed by shrinking the tumor rather than by changing its microenvironment.

**The trap that must be closed before any reward is written.** The hot score rises when the tumor
shrinks, because a smaller tumor has a higher contact fraction for the same number of T cells. Any
reward built on it is then a reward for killing, dressed as a reward for immune infiltration. The
test is a control measurement, not an argument: run random, constant and untreated policies and
regress the hot score on tumor size. If the hot score is explained by size, the score is wrong and
the reward must not be written. This is measured **before** training, not diagnosed after it.

**What this repository already has for it, and what it does not.**

Already built and tested:

- the four gates and the model declaration — a phenotype series needs its own declared model with
  generated digests, and `tme-nucleus` is the worked example of building one here;
- `domain.layout` — the barrier ring, the phenotype layouts and the immune band are exactly
  `ellipse`, `distance_to`, `shell`, `scatter` and `stack`, which is how `tme-nucleus` was seeded;
- `results.cells` — the contact score needs the cell matrix read by name, including `pressure` and
  the cell type, which this reader gives and a row index does not;
- `summaries.spatial` — the spatial summaries a hot score is built from;
- `explore.identifiability` — measurement 2 above, with no new code;
- `domain.paired` — the paired statistics every one of the three measurements needs.

Not built, and each one is a named cost:

- **a larger domain.** The present 64 µm box cannot hold a barrier ring: a ring needs a tumor radius
  of order 100 µm and a ring thickness of order 30 µm, so the box must grow to several hundred µm.
  Nothing here has been run at that size, and the step time must be **measured** before the size is
  chosen, not estimated.
- **the contact score itself**, with its size control.
- **a policy**, which this repository has never driven. Everything here is a one-shot evaluation of a
  parameter point; a control study needs a sequence of actions inside an episode, which is an
  execution-layer capability that does not exist and must not be assumed cheap.

**What this is not.** It is not a plan in force and it is not registered. The first measurement
costs five untreated runs per phenotype and no training, so the honest next move is that
measurement and a registration written against it — not a model built to completion and then
screened.

**What would make it dead rather than pending.** Measurement 1 failing, or measurement 2 finding
that a scalar summary of three numbers carries every noise unit the spatial channels carry. Either
outcome is a result worth a `CLOSED.md` row, and both are reachable for a cost measured in engine
calls rather than in training steps.

## 2027-01-02 — A fibroblast barrier and a softening chemical, for the `excluded` phenotype

The owner's idea: a fourth cell type, a fibroblast, forms the physical barrier around the tumor
that `excluded` stands for, and a chemical makes the tumor (or the barrier) more ductile, so T cells
cross it. Today `excluded` is a ring of 16 macrophages, which cover about 270 µm of a 180 µm
circumference and are **not a wall** (`models/tme-cold/README.md`); the engine has no fibroblast and
no extracellular matrix.

In PhysiCell the barrier would be a non-motile cell type with a large radius, a high adhesion and a
high repulsion, and the chemical a substrate whose concentration lowers those two through rules
(`cell, substrate, decreases, adhesion`, `... repulsion`), so the lever has one dimension and a
readable mechanism. It is a new model (one cell type, one substrate, a few rules, a layout), built
with `/physicell-model-building` and a constant sourced with `/source-a-parameter` each, and the
biological choice of it is the owner's.

**What would have to be true.** (1) With the barrier and no chemical, the T cells of the `excluded`
layout do **not** reach the tumor within the horizon, while the same T cells reach it with the
barrier removed — otherwise the barrier is decoration. (2) The chemical opens `excluded` and does not
change `desert` arrival time (it is specific, measurement 3 of the IDEAS.md cold-to-hot plan). (3) The
arrival time `A` of R8, or whatever R8 shows to replace it, separates the opened from the closed
barrier by more than three pooled seed sd.

Not registered. It needs R8 first, because a barrier is only a barrier against a T cell that is
otherwise attracted to the tumor.
