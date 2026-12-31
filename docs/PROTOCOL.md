# Protocol

How an experiment enters this repository: **register, run, gate, log.** Four steps, none
optional, and the first costs one paragraph.

The reason the protocol is written down instead of remembered: a simulation can be re-run until
it agrees, and a spatial summary can be chosen after seeing the result. Neither leaves a trace in
the final number. Writing the reading down beforehand is the only cheap defence against both.

## 1. Register

Append to [PREREG.md](../PREREG.md) before the data exist: hypothesis, the success number, the
kill number, the control, the power, and every quantity that will be read. A quantity read but
not registered is exploratory and cannot carry a verdict on its own.

First, read [CLOSED.md](../CLOSED.md). Most registrations that get drafted are for questions
already answered no, and that check costs one file read.

The kill line must be reachable. "Kill if the effect is zero" is not reachable with five seeds;
"kill if the paired difference is under 20 return units at n = 12" is.

## 2. Run

One folder per experiment, `experiments/<date>_<id>/`, containing `DESIGN.md`, the run script and
the analysis. The script takes the seeds and the conditions as arguments; nothing is edited
between runs. A condition changed by editing a script is a condition that cannot be reproduced.

Placement matters more than it looks: one process per pinned core, one thread per process. An
asynchronous-stepping gain was measured at 1.06, 1.12 and 1.33 for 2, 4 and 8 workers on
performance cores with one thread each — an earlier 4.1% figure was thread-confounded, i.e. the
machine, not the method, produced it.

**Five seeds minimum, and every number carries mean ± sd over them** ([L3](../LAWS.md)). A single
seed is an anecdote about a random number generator.

## 3. Gate

Three gates, before any batch. Each one has to be shown **failing** on a deliberately broken input
before it is trusted — a gate that has never failed has never been tested, and a gate that passes
everything is a decoration.

**What actually runs, measured 2026-12-31, because that sentence was a decoration here too.** Gate A
runs on every engine call. Gate D runs once per study on the digests and once per call on the episode
count. Gates B and C are called by `study.confirm_gates`, which a study runs once, before its own
calls: two engine calls, compared file by file, then the dose read out of the second's last frame.
A study that never calls it is not thereby exempt — its record carries `gates.requested = false`,
which is the distinction gate D had to learn after 800 calls were recorded as not requested. Each
gate was shown failing on a real case: B on the 56 files of two identical runs, C on the diffusion
length. Where the evidence for a gate was measured in another project, its own section says so.

### Gate A — the rules loaded

PhysiCell loads a rules CSV relative to the working directory and says nothing when it finds
nothing. The run then completes, reports plausible numbers, and is an untreated run wearing a
treated run's label. This has happened, which is why it is [LAW L2](../LAWS.md).

*Check:* read the loaded-rule count back from the engine's own output and compare it to the row
count of the CSV that was written. Equal, or the run is void. Not "the file exists" — the count.

### Gate B — the repeat is bit-identical

The same seed, run twice, must give the same output. When it does not, every difference measured
afterwards is partly noise of unknown size.

*Where it is called:* `study.confirm_gates`, the step a study opens with, before its batch. Gates
A and D fire inside every call because they cost nothing; gates B and C cost engine calls, so they
are paid twice once rather than twice per point. The call refuses outright when the settings
declare more than one OpenMP thread, and its verdict is stamped into the result record under
`gates`, so it outlives the run tree that `drop_frames` deletes minutes later. A study that never
calls it writes `{"requested": false}` there: absent and not requested must not read alike.

*Check:* two runs at one seed, compared field by field. An earlier bridge measurement is the model
for the readout: cell counts matched for 510 simulated minutes, and because a bit-identical
standalone control existed alongside, a divergence of 1e-15 was readable as a real event rather
than lost in tolerance. Without the control, that number means nothing.

Worker pools complicate this. A worker that segfaults on reset and is replaced replays its
initial-condition seed, so the batch silently contains duplicated initial conditions. The fix is
in the vroom fork and in PhysiGym since 2026-11-23, and it needs a rebuild to take effect — a run
on an unrebuilt checkout still has the bug.

*Measured* (PhysiCell 1.14.2, stock config, seed 5, 1 h simulated). A raw byte comparison refuses
every honest repeat: two runs at one thread write 220 files each and **56 of them differ** — the
28 XML on `<current_runtime>`, `<created>` and `<last_modified>`, the 28 SVG on their wall-clock
footer. Every `.mat`, `.txt` and `.csv` is byte-identical. `backend/gates.py` removes exactly
those four things and compares everything else verbatim, and it reports provenance-only matches
apart from identical ones so a widening canonicalisation is visible.

**The thread count is part of the result, not a performance setting.** One thread against two, same
configuration and same seed: 114 of 220 files differ, `final_cells.mat` among them. A number cannot
be read across a change of it. The count the engine obeys is `<omp_num_threads>` in the settings
XML — `main.cpp:91` calls `omp_set_num_threads` from it after loading the settings, overriding
`OMP_NUM_THREADS`, so the environment variable alone leaves a run on the XML's count while its
record claims otherwise.

### Gate C — the dose arrived

A commanded dose is not a delivered dose. The action may be clipped, the substrate may not
diffuse to the cells, or the boundary condition may hold the centre at zero.

*Where it is called:* `study.confirm_gates(..., substrate=..., expect_dose=...)`, the same opening
step as gate B, on the last microenvironment frame of the first confirmation run. An untreated arm
passes `expect_dose=False`, which is a claim and not an exemption: a control whose field shows the
drug refuses.

*Check:* measure the substrate field itself, not the action. The domain and the diffusion length
decide what the action can do ([L9](../LAWS.md)): on a 64 µm domain at D = 0.3 the diffusion
length is 2.45 µm — below the injection radius, so a centre is reachable and a boundary influx
never arrives; at D = 300 the field is uniform and aiming is deleted. These are properties of the
geometry, not choices to be argued about.

The verdict is pure — densities in, verdict out — and the reading belongs to `results/`. It
separates *nothing arrived* from *it arrived somewhere else*, because the first is a control loop
that never wrote into the microenvironment and the second is one that aimed wrong.

*Measured* on this checkout's model, where `drug_1` has `diffusion_coefficient = 0` and no
Dirichlet condition, so direct voxel injection is the only route in: the bare engine leaves it at
zero in all 3969 voxels of all 20 frames, whatever dose a controller believes it commanded. That
is gate C's failing case with nothing broken on purpose. Raising `<initial_condition>` to 0.4
gives 3969/3969 voxels reached and a peak of 0.0199 after an hour of decay at 5e-2.

### Gate D — the model is the model it says it is

A, B and C each catch a simulation that ran and lied about its result. D catches the step before: a
simulation that ran the **wrong model** and had no way to say so.

*The failure it was built from.* On 2026-12-30 a closed study, its registration and the README were
all found to name the wrong model. The configuration driven by every run was whatever happened to
sit in the engine checkout's `config/`; nothing declared what that was, so nothing could notice.
Prose would not have caught it. A declaration confronted with a measurement does.

*Check:* every model declares itself in a `model.toml` under [`models/`](../models/README.md), and
`backend/model.py` refuses the run on any disagreement with the checkout. Four named comparisons —
engine and version against `VERSION.txt`, cell types and substrate names **in order** against the
settings XML, the rule count against the rules file, the cell count against the cells file — plus
a SHA-256 per file.

*A model may hold more than three data files.* `[files.variants]` declares one initial condition per
arm of a comparison, each digested and compared like any other file. The engine reads only
`cells.csv`, so a study that compares arms writes the arm's file over `cells.csv` **in the run's own
directory** and records which one it wrote. Without the field the arm files would be the one part of
a model gate D cannot see: undeclared, undigested, and free to change between the day the arms were
designed and the day they were driven. Choosing an arm stays the study's choice; the files it chooses
between are the model's.

*Why both.* The digest subsumes the named fields: a diffusion coefficient, a boundary condition, an
initial value or a cell position can all move while every name and count stays identical. The named
fields are kept because **a digest says that something changed and never what**, and a refusal
naming a rule count is actionable where two hexadecimal strings are a bisection.

*Where the named count is not redundant at all.* Gate A compares the rules the engine *added*
against the rules the CSV *declares*. Both numbers come from the same file, so a truncated CSV
satisfies gate A. Only a count held outside the file catches that.

*`episodes_per_call` is a price, not a detail.* This checkout's `main.cpp:49` loops
`for (int i_episode = 0; i_episode < 4; i_episode++)` and the four episodes are bit-identical under
a fixed seed. One engine call therefore costs four simulations and yields one measurement: R1's 400
calls were 1600 simulations. A budget in calls is not a budget in compute until this field is read.

*A refusing gate needs somewhere to put what it refused.* Facing a red digest, the only move an
operator has is to re-declare it — and that destroys the only copy of the state that caused the
refusal. The gate would trade a silently wrong model for a silently erased one. So the refusal names
a command instead:

```sh
python -m agentic_labo.backend.model capture --name <name> --episodes-per-call <n>
python -m agentic_labo.backend.model check models/<name>
```

`capture` copies the three files as they are **now** into `models/<name>/files/` and writes a
generated declaration beside them. The divergent state becomes an owned model like any other: it can
be driven, compared against the model it diverged from, and cited in the log. A disagreement becomes
a measurement. The capture refuses to write inside the engine checkout, refuses to overwrite an
earlier capture — keeping the earlier state is the point — and is itself put through gate D before
it is reported, because a generated declaration that disagrees with its own files is a bug in the
generator.

*Where the gate sits: once per study, and once per call, for different reasons.* A study rewrites
the settings XML on purpose — a parameter search is nothing else — so a digest compared on every
call would go red on every call and teach its reader to ignore it. The digests therefore belong to
one call at the top of a study:

```python
declaration, report = open_study("tme-three-type", engine=engine)
```

It resolves the declared files, confronts every named field and every digest with the disk, and
hands back the model the study is then allowed to drive. After that, every parameter the study
writes is a parameter it chose. R1 spent 2.5 h of engine time without this call.

Per call, only two things are recorded and one is checked. `run_once(..., model=declaration)`
writes `model`, `episodes` and `gate_d` into `run.json`, so a result read next month names its
model instead of leaving that to a folder name; and it compares the episodes the call actually
wrote against the declared count. That comparison is cheap and has no substitute: every episode
that did run is correct, so A, B and C all pass, and only this one reads the number the budget was
computed from. `RunSpec.model` carries the declaration into the worker process, so a batch records
it for every call without the study repeating itself.

**`model=` defaults to `None`, and that default is how this gate went unasked for 800 calls.** R1, R2
and R3 all built their specs without it. A capability that a study must remember to request is a
capability a study will forget; the default stays for the tests, and a study that omits it is now the
exception the code comments name.

*The declaration is generated, never typed.* The only error gate D has caught so far was a
hand-typed count.

*Measured.* The gate refused its own first declaration: `models/tme-three-type/model.toml` declared
291 cells, taken from `wc -l` minus a header. The file has no trailing newline, so it holds 293
lines and 292 cells. The off-by-one was caught on the gate's first run against the checkout. Running
`capture` on the same checkout afterwards regenerates that declaration field for field — 292 cells
and the same three digests — which is what makes the corrected version trustworthy rather than
merely re-typed.

## 4. Log

Append to [RESEARCH_LOG.md](../RESEARCH_LOG.md) in the session that produced the result, not
later. The entry states what was run, the numbers with their spread, the reading fixed beforehand,
and one `**Verdict:**` line. The verdict is copied to [VERDICTS.md](../VERDICTS.md) and so has to
stand alone.

Then close the loop: flip the registration's status, and if the result generalizes beyond its run,
propose it as a law. Most proposals die there, which is the point of having the file.

A session that measured nothing writes no entry. A session that failed to measure what it
intended writes one saying so — an unrecorded dry hole gets dug twice.

## The three families of claim, and what each costs

| Claim | Cheapest honest evidence |
|---|---|
| "It is faster" | the same results as the reference, then a wall time. [L1](../LAWS.md). Never the wall time alone. |
| "It is calibrated" | a held-out score **and** posterior contraction. A point estimate is not a calibration. [L4](../LAWS.md). |
| "The policy is better" | the same seeds, the same evaluation model, mean ± sd, and the ranking of policies examined as well as their returns. |

## Evaluating the agentic layer itself

Step 6 of [NEXT.md](../NEXT.md) is the part nobody upstream has attempted, and it is an experiment
like any other — so it is registered, gated and logged like any other.

The design is an **ablation**, not a testimonial: run three or four tasks with and without the
reviewer agent and the hooks, and count the conclusions that change after review. Three
measurements, all read from logs and never estimated:

1. wall time per experiment,
2. human decisions per experiment,
3. controls the reviewer found that the unreviewed run missed.

Without the ablation, a write-up about the agentic layer is a report on the use of an assistant.
With it, the third measurement is the interesting one, because a control that was missed is a
result that was wrong.
