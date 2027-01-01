# Research log

Append-only. One entry per session that produced a result: a run finished, a number was
measured, a hypothesis died. Nothing is edited after it is written — a later entry corrects an
earlier one and says which.

A logged, gated result beats every other document in this repository. When this file and
`NEXT.md` disagree, this file is right and `NEXT.md` is stale.

**Format.** Every entry carries a date, a title, what was run, the numbers with their spread,
and a mandatory one-line `**Verdict:**`. The verdict is the only part copied to
[VERDICTS.md](VERDICTS.md), so it has to stand alone.

```markdown
## 2026-12-29 — <what the session settled>

**Ran.** <command, machine, how many seeds, how long>
**Measured.** <numbers, each with mean ± sd and n>
**Reading fixed beforehand.** <the criterion, or "none — exploratory">
**Verdict:** <one sentence that answers the question or says it stayed open>
```

A session that measured nothing writes no entry. A session that failed to measure what it
intended writes an entry saying so — a dry hole is a result, and an unrecorded dry hole gets
dug twice.

---

## 2026-12-29 — Repository opened

**Ran.** Nothing. This entry records the starting state so later entries have a baseline.

**Inherited, measured elsewhere.** The numbers carried from the PhD repository are listed in
[README.md](README.md) with their run conditions. They were measured on the thesis model, not
on anything in this repository, and none of them transfers by assumption.

**Inherited, not measured.** Two gaps are open from the first day, both recorded in
[NEXT.md](NEXT.md):

- The cold model (`PhysiCell_cold`, branch `cold-model`, `d546d2d5`) runs at
  `dt_diffusion = 0.1`, a working value that was never confirmed. The paired harness that would
  confirm it exists (`exploration/immune_gym/dt_stat.py`) and has not been run to a conclusion
  on that model. On the thesis model the validated value is 0.05, at 160 paired seeds — a
  different model, so it does not carry.
- `cold-model` (`d546d2d5`) descends from `PhysiCell_vroom_vroom` `main` (`516fb300`). Which of
  the fork's accelerations it inherited is untested: the two trees have not been compared.

**Verdict:** The repository starts with two unmeasured speed claims in its own dependency, both
of which [LAWS.md](LAWS.md) L1 forbids relying on until a correctness check passes.

## 2026-12-29 — The IGF rule is sourceable; the IGF rate is not

**Ran.** Three PubMed searches through the connector, then metadata on four records. No
simulation. The thesis TME model has its rules grounded and its parameters undefended, and IGF
was the rule with no citation at all.

**Measured, about the search tool.** PubMed joins terms with AND, so an added term can empty the
result set with no error: `tumor-associated macrophages IGF-1 secretion tumor proliferation`
returned 15; `macrophage polarization kinetics time course M1 M2 hours` and `macrophage
repolarization kinetics single-cell` each returned 0. *(Corrected in the same session: this
paragraph first read "four terms worked, six did not", which the three queries above contradict —
the query that returned 15 is the longest, and a four-word one returned 0. Term count did not
decide it. What separates them is entity words, which appear in abstracts, from method words
(`kinetics`, `time course`, `single-cell`), which authors rarely write.)* bioRxiv has **no keyword
search** — date range and subject category only — so it cannot answer "is there a preprint about X"
at all.

**Found, according to PubMed.** TAMs and myofibroblasts are the main in vivo source of IGF-1 and
IGF-2 and drive chemoresistance through insulin/IGF receptors; 72% of patient biopsies showed
activated receptors, correlated with CD163⁺ TAM infiltration, and IGF blockade sensitized
pancreatic tumors to gemcitabine in vivo (Ireland et al., *Cancer Res* 2016,
[10.1158/0008-5472.CAN-16-1201](https://doi.org/10.1158/0008-5472.CAN-16-1201)). The same axis
holds in ovarian cancer (Liu et al., *Oncol Rep* 2018,
[10.3892/or.2017.6148](https://doi.org/10.3892/or.2017.6148)) and in lung cancer, where IGF-1
also promotes M2 polarization via GRP78 — so M2 → IGF → M2 is a **loop**, which the model does not
have (Zhang et al., *Cell Mol Life Sci* 2021,
[10.1007/s00018-021-03997-2](https://doi.org/10.1007/s00018-021-03997-2)).

**Not found.** No secretion rate, no diffusion coefficient, no time constant, in any of the four
records read. The searches that aimed at kinetics returned nothing.

**Verdict:** The IGF rule is grounded in three tumor types and now citable; the IGF rate stays
`chosen`, and a sensitivity measurement over its range is what would make the manuscript sentence
honest. A missing feedback — IGF onto M2 polarization — was found that the model does not
represent.

---

## 2026-12-29 — One engine, several branches

**Asked.** The PhD accumulated four sibling PhysiCell trees (a working tree, a pristine 1.14.2
denominator, the accelerated fork, a cold-model worktree). Does this repository inherit that
layout?

**Decided (owner's call, not a measurement).** No. One fork, three kinds of branch: `upstream`
(pristine 1.14.2, the only valid speedup denominator), `accelerated` (the vroom solver),
`<model>-model` (one per model series). `PHYSICELL_ROOT` names the repository; the branch is what
a number reports.

**What it buys, concretely.** The question "which accelerations does this tree carry?" — currently
unanswerable for `cold-model` (`d546d2d5`) against vroom `main` (`516fb300`), because the two trees
were never compared — becomes `git merge-base`. A speedup claim becomes a diff plus two
measurements on the same model. A solver fix lands once instead of four times.

**What it costs.** Every branch switch invalidates the build: rebuild before measuring, or a
number is attributed to the wrong engine. [L7](LAWS.md) still applies — a model branch's number is
not a statement about `accelerated`.

**Not done.** Migration. The four PhD trees still exist and still hold running work; nothing here
moves them. When is the owner's.

**Verdict:** Layout decided and written into [INTEGRATION.md](docs/INTEGRATION.md),
[UPSTREAM.md](docs/UPSTREAM.md) §4, the README, `logentry`, `explorer` and `red-team`. The
denominator is now a branch name, which is checkable; it was a directory name, which was not.

---

## 2026-12-29 — The central claim is not novel as a mechanism

**Asked.** Is "calibrate for the decision, not for the fit — train the policy over the calibration
posterior instead of at one point" a new claim?

**Ran.** A literature review (second reader, adversarial brief). PubMed through the connector:
PhysiCell + calibration + Bayesian → 0; RL + ABM + tumor microenvironment + policy → 0. Web search
for the robotics line. bioRxiv was **not** screened: it offers date and category only, which
cannot test a method question, so its silence is an unchecked gap.

**Found.** The mechanism is established in sim-to-real robotics and the point-estimate comparison
is already published. BayesSim (RSS 2019) is the original; NPDR (CoRL 2021) iterates it; BayRn
(2020) drives it by return; **DROPO** (*Robotics and Autonomous Systems* 2023) fits a distribution
rather than a point, compares against point-estimate system identification, **and** includes a
misspecified scenario — it is the same experiment. "Calibrate for the decision" is
decision-focused learning (Elmachtoub & Grigas; Donti et al.), and certainty-equivalence
suboptimality is older still. Worse: it is not a theorem. Ghosh et al. (NeurIPS 2021) prove a
policy optimal over the posterior's MDPs can be arbitrarily suboptimal on the truth — beaten by a
random policy in their construction — because a memoryless policy solves an epistemic POMDP only
approximately. Full list and verification status in [docs/PRIOR_ART.md](docs/PRIOR_ART.md).

**Not found.** Any of it on an agent-based biological simulator. Emulator-based Bayesian
calibration of cancer models exists (CISNET) and RL on ABMs exists; the two lines do not join.

**The objection that lands hardest.** This project's reward pays for acting less, so a
posterior-trained arm can win mean return by being timid rather than robust — and broad
randomisation is *known* to produce exactly that. Mean return ± sd cannot separate the two. This
became [L10](LAWS.md).

**Verdict:** Reframed. The contribution is **not** "a posterior beats a point"; it is **where that
stops working on a stochastic ABM**, where per-episode seed noise may exceed the posterior's
parameter spread and misspecification is a missing rule rather than a wrong number. A boundary
condition is publishable; a rediscovery is not. The experiment also shrinks: drop the
three-calibrator axis, calibrate two parameters by grid + rejection ABC, and take the point arm as
the mode of that same surface so the optimiser is held fixed.

---

## 2026-12-29 — Gate A built and shown failing against the real engine

**Ran.** `config.py`, `backend/gates.py` and `backend/run.py` written, then gate A exercised
three ways: on canned logs built from `core/PhysiCell_rules.cpp`, on a stand-in binary that
mirrors `parse_csv_rules_v3`, and on the real PhysiCell 1.14.2 (branch `main`, commit `d5a7016a`,
one OpenMP thread, `max_time` cut to 60 simulated minutes, this laptop).

**Measured.** The premise of the gate, which had never been measured here:

| Scenario | Exit code | Rules added | Output written | Gate A |
|---|---|---|---|---|
| Stock configuration, wrong working directory | **0** | **0 of 6** | 4 complete episodes | refused, on 3 counts |
| Same configuration, prepared in its own directory | 0 | 6 of 6 | 5 entries, 7.3 s | passed |
| Rules CSV emptied, `expect_rules=True` | 0 | 0 of 0 | — | refused |

The wrong-directory run's only evidence was **one warning on line 223 of 2424**. It finished, it
wrote a full readable output tree, and it was untreated. n = 1 per scenario: these are
deterministic configuration outcomes, not seeded measurements, so a spread would be theatre.

**Reading fixed beforehand.** The gate had to refuse every broken scenario *before* being shown
to pass one — a gate only ever seen to pass may be a function returning `True`. Held: 44 unit
tests, of which 9 assert a refusal, plus the 2 integration tests above.

**Three of my own counters were wrong against the engine's source**, found by reading
`PhysiCell_rules.cpp` after writing them, not before: the row splitter must fall back to tab when
the comma split is not 8 fields (line 1780); a comment is tested on the *unstripped* first field
(1788), so `  //x` is a misformed rule and not a comment; the line filter is `line.size() > 0`
(1809), not a strip. A fourth is a blind spot kept on purpose: `input[n].empty()` is false for a
single space (1713), so a space in a numeric column is read as `atof(" ") == 0`, the rule loads,
the counts match and the gate passes. That is a parameter defect, not a loading defect.

**One scoping bug, caught by writing the test XML differently from the stock file.** Rewriting
`<folder>` to `./config` with a first-match substitution passes against
`config/PhysiCell_settings.xml`, whose `<cell_rules>` happens to open at line 3 — and that file
also holds `<folder>output/</folder>` in `<save>` (line 39) and another `<folder>` in
`<initial_conditions>` (line 671). Move `<cell_rules>` below `<save>` in a model's XML and the
rewrite silently redirects the output directory. The rewrite is now scoped to the block.

**First measured exit code was 255, and it flattered the demonstration.** It came from a missing
`config/cells.csv`, not from the rules. Withholding only `cell_rules.csv` gives exit 0, which is
the failure as it actually happens and the entire reason a counting gate is needed.

**Verdict:** Gate A works and is the right shape — a **count**, not a file-existence test —
because the failure it catches exits 0, writes four complete episodes and warns once in 2424 lines.
Gates B (bit-identical repeat) and C (the dose arrived) are not written, `results/` cannot read a
finished run, and no MCP server exists.

---

## 2026-12-29 — Gates B and C built; two OpenMP threads break the repeat

**Ran.** `backend/gates.py` extended with gate B (the repeat is bit-identical) and gate C (the
dose arrived), `results/microenvironment.py` written to read the substrate field, then four runs
of the stock configuration on PhysiCell 1.14.2 (branch `main`, commit `d5a7016a`, seed 5 pinned by
the XML, `max_time` cut to 60 simulated minutes, 6.3-7.0 s of wall clock each, this laptop).

**Measured.**

| Gate | Case | Files identical | Provenance-only | Differing | Verdict |
|---|---|---|---|---|---|
| B | one thread, twice | 164 / 220 | 56 | **0** | passed |
| B | one thread vs two | 70 / 220 | 36 | **114** | refused |

| Gate | Case | `drug_1` peak | Voxels reached | Verdict |
|---|---|---|---|---|
| C | no injection, 20 frames | **0** | 0 / 3969 | refused |
| C | `<initial_condition>` 0.4 | 0.0199 | 3969 / 3969 | passed |

n = 1 per case: these are deterministic configuration outcomes, not seeded measurements.

**A raw byte comparison would have refused every honest repeat.** 56 of 220 files differ between
two runs of one seed: 28 XML on `<current_runtime>`, `<created>` and `<last_modified>`, 28 SVG on
their wall-clock footer. Every `.mat`, `.txt` and `.csv` is byte-identical, so the model output
was already reproducible and the gate's whole difficulty was in not hiding anything else. It
removes those four things and compares every other suffix verbatim, and it counts provenance-only
matches apart from identical ones, so a canonicalisation that quietly widened shows up as that
count rising.

**Two traps in the canonicalisation, both found by reading real output rather than assuming it.**
`<current_runtime units="sec">0.324645</current_runtime>` carries an attribute, so a regex closing
the tag after the element name matches nothing, silently, and every repeat then looks like a real
difference. And the SVG holds **two** time strings: line 16 is simulated time
(`Current time: 0 days, 1 hours, and 0.02 minutes`) and line 1220 is the wall-clock footer.
Stripping both would let a run of the wrong duration compare equal. The pattern is anchored to a
whole line and requires the `minutes, and <number> seconds` tail, which the simulated line lacks.

**The thread count is part of the result.** One thread against two, same configuration and same
seed, gives 114 differing files with `final_cells.mat` among them. A number cannot be read across
a change of it. This also exposed a defect in `run_once`: it set `OMP_NUM_THREADS` and nothing
else, while `main.cpp:91` and `:123` call `omp_set_num_threads(PhysiCell_settings.omp_num_threads)`
after loading the settings, once at startup and again at every episode reset. A run asked for at
`threads=8` against the stock XML ran on **one** thread and wrote 8 into its record — a thread
count that would have exonerated exactly the result gate B's own refusal message tells the reader
to suspect. The count is now written into the prepared XML, and a settings file that declares no
`<omp_num_threads>`, or declares it twice, is refused.

**Gate C needed no sabotage to fail.** `drug_1` has `diffusion_coefficient = 0` and its Dirichlet
condition is disabled, so nothing enters at the wall and nothing moves once inside: direct voxel
injection is the only route in, and the bare engine with no control loop writes the substrate as
zero in every voxel of every frame however much dose a controller believes it commanded. The
passing case raises the initial condition to 0.4 and reads 3969/3969 voxels at a peak of 0.0199,
decayed from 0.4 at 5e-2 over the hour — uniform, because with `D = 0` a uniform start stays
uniform.

**Reading fixed beforehand.** Each gate had to be shown refusing before being shown to pass, on
the real binary and not only on fixtures. Held: 20 unit tests for gates B and C with every refusal
written before its passing case, 12 for the reader, and 5 integration tests. 224 unit tests pass
in 3.4 s with no PhysiCell; the 5 integration tests are deselected without `PHYSICELL_ROOT`.

**Verdict:** All three gates now exist and each has been shown refusing against the real binary
before passing. Gate B needs a canonicalisation, measured rather than assumed — 56 of 220 files
differ on provenance alone — and two OpenMP threads at one seed break the repeat on 114 of 220
files, so the thread count is an experimental condition. `results/` reads the microenvironment
matrix only; there is no cell reader, no batch runner and no MCP server.

## 2026-12-29 — The cell reader: a label name is not a row number

**Question.** Every spatial summary needs the per-cell output (`*_cells.mat`). How is a quantity
named in it, and can a reader address one by name?

**What was measured first.** On a real frame of this model, `output00000001_cells.mat` holds one
matrix named `cells` of shape **(133, 294)** — rows are quantities, columns are cells. The names
are not in the matrix: they are in the frame's **own** XML, `<labels>` at line 97, **76 labels
summing to 133 rows**, contiguous from index 0. Two facts decided the design.

**A label name can occur twice.** `elapsed_time_in_phase` appears at index **8** (the cycle phase)
and at index **25** (the death model). In the frame I read, the two columns held **equal values**.
A reader that took the first match would have returned a plausible number from the wrong
quantity, and no assertion on the values would have caught it. `of()` therefore refuses the bare
name and names both indices; `occurrence=` selects one deliberately.

**A row number is not a constant.** Row 20 is `pressure`; `dead` is at index **26**. Every
multi-component label shifts the offsets of all later ones — `position`(1,3), `orientation`(13,3),
`velocity`(17,3), `death_rates`(28,2), `chemotactic_sensitivities`(64,5), and more. Since the
index *is* the running offset, `cell_labels` refuses a gap or an overlap rather than silently
shifting every later label; `read_cells` refuses a row count that disagrees with the labels, and a
`cell_type` value the settings XML does not declare.

**Reading fixed beforehand.** The reader had to be shown refusing before passing, on the real
binary. Held: 23 unit tests with every refusal written before its passing case, plus one
integration test against a fresh run — 76 labels, 133 rows, per-type counts summing to the cell
count (`{'tumor': 232, 't_cell': 48, 'macrophage': 16}` on the last frame of a one-hour run), and
`AmbiguousLabelError` raised for `elapsed_time_in_phase`. 247 unit tests pass in 2.7 s with no
PhysiCell; 6 integration tests pass against PhysiCell 1.14.2 in 64 s.

**Verdict:** `results/` now reads both outputs. A quantity is addressed by name, never by row,
because the offsets move with the model's label list; and a name that occurs twice is refused
rather than guessed. Still missing before any number over a *set* of runs: the batch runner,
`taskset`, retries and `cost.csv`.

## 2026-12-30 — The synthetic twin: the rate is recovered, the adhesion is not, and both at the same discrepancy

**What ran.** [R1](PREREG.md) in full: one truth, then **400 engine calls** — 2 methods × 5
replicates × a budget of 40 — in **154.1 min** of wall time on six workers pinned one per physical
core, **8.98 core-hours** in all. The truth at (2.5e-3, 1.0) gives counts (374, 509, 723, 1008) and
radii (17.22, 17.29, 17.29, 17.48) µm at the four biopsy times. Results:
[`experiments/2026-12-29_twin/results.json`](experiments/2026-12-29_twin/results.json).

**The registered reading.** Relative error |θ̂ − θ|/θ, mean ± 1 sd over the 5 replicates, against
the control, which is each replicate's first prior draw.

| | rate | adhesion | discrepancy at the best point | s per call |
|---|---|---|---|---|
| evolution | **0.040 ± 0.041** | 0.466 ± 0.260 | 0.872 ± 0.254 | 87.9 ± 41.6 |
| random | **0.058 ± 0.070** | 0.602 ± 0.254 | 0.869 ± 0.247 | 73.9 ± 30.8 |
| control (one prior draw) | 0.238 ± 0.162 | 0.581 ± 0.260 | 2.190 ± 1.058 | — |

**Verdict: partial, and the half that failed is the interval clause, not the effect.** R1 asked for
two things at once: a mean error below half the control's, **and** disjoint ±1 sd intervals. The
first holds by a factor 6 and 4. The second does not: evolution spans [0.000, 0.081] against the
control's [0.076, 0.400], an overlap **0.005 wide**. With n = 5 the control's sd is set by its best
and its worst draw — one replicate drew 0.028 and another 0.398 — so that clause tested the spread
of the prior more than the gain of the search. It is reported as registered. The kill clause did
not fire: both searches beat the control on the rate.

**The adhesion was predicted not to be recovered, and it is not recovered.** The two unpaired means
are 0.602 ± 0.254 against the control's 0.581 ± 0.260. **This entry first read that gap as a
direction — "further from the truth than the prior" — and that reading was wrong.** The design
pairs the selected point against the control on the same noise seed, the same search seed and the
same 40 calls; the control *is* the first proposal of that very run. [LAW L3](LAWS.md) therefore
requires the per-replicate difference, which is `[+0.351, −0.023, −0.450, +0.223, 0.000]`, mean
**+0.020 ± 0.306, se 0.137 — 0.15 standard errors from zero**. Evolution: −0.115 ± 0.366, 0.70 se.
Neither has a measurable sign. The correct verdict is **not recovered, no measured direction at
n = 5**, and it is recorded with its arithmetic in the
[re-analysis](#2026-12-31--the-paired-re-analysis-r1s-adhesion-verdict-had-the-wrong-sign) below.

What survives unchanged is the mechanism: the two methods reach **the same discrepancy** (0.869 and
0.872, a difference far inside their sd) while recovering **opposite adhesions** — 1.27 ± 0.65 and
0.86 ± 0.56. The data fit as well at either. And the *rate* clause holds paired as well as
unpaired: −0.180 ± 0.206 (1.96 se) for random and −0.198 ± 0.181 (2.44 se) for evolution.

**One replicate bought nothing with 40 calls.** In replicate 4 the first prior draw was the best
point for **both** methods, at an error of 0.028 on the rate. The search is a gain in expectation,
not in every replicate, and with 5 replicates one such draw is 20% of the sample.

**What the two methods cost is not what they are worth.** The evolution strategy is better on the
rate (0.040 against 0.058, and a recovered value of 0.0025046 ± 0.000153 against
0.0025361 ± 0.000235) yet it costs **19% more per engine call** (87.9 against 73.9 s). It
concentrates on the truth, and near the truth the tumor is larger, so each call runs longer.
Equal-budget comparisons between calibration methods must therefore be read in **core-hours as well
as calls** — 4.88 against 4.10 for the same 200 calls — or the better method is charged nothing for
being better. The budget in [NEXT.md](NEXT.md) step 3 is written in calls; it needs the second
column before CMA-ES, BO and ABC-SMC are compared.

**Verdict:** the laboratory recovers a parameter the data constrain, by a factor 4 to 6 over
guessing, and names the one it cannot. What it does not yet have is a second observation channel
able to see the adhesion: until one exists, step 3's posterior will be wide in that direction for a
reason that is in the data, not in the method.

---

## 2026-12-30 — R2: a local-packing channel, against the parameter R1 could not recover

**Run.** [R2](PREREG.md) as registered, paired with R1 to the letter: same truth
(rate 0.0025, adhesion 1.0), same 40 calls per method and replicate, same 5 noise and search
seeds, same two methods. The only change is a **third observation channel** — the median
nearest-neighbour spacing at each of the four biopsy times — and its noise, 0.05, fixed before the
run at four times the spread the seeds showed. The pairing is literal and was verified before
launch: R2's truth observation prints the same counts and the same radii as R1's, to every digit.
190 min, 400 engine calls, results in
[`experiments/2026-12-29_twin/results_r2.json`](experiments/2026-12-29_twin/results_r2.json).

**The registered reading.** Relative error |θ̂ − θ|/θ, mean ± 1 sd over the 5 replicates.

| | rate | adhesion | discrepancy at the best point | s per call |
|---|---|---|---|---|
| evolution | 0.068 ± 0.034 | **0.161 ± 0.098** | 0.979 ± 0.189 | 125.0 ± 129.8 |
| random | 0.091 ± 0.061 | **0.295 ± 0.194** | 1.022 ± 0.207 | 73.4 ± 31.6 |
| control (one prior draw) | 0.238 ± 0.162 | 0.581 ± 0.260 | 2.171 ± 0.837 | — |
| *R1, same replicates* | *0.040 ± 0.041* | *0.466 ± 0.260* | *0.872 ± 0.254* | *87.9 ± 41.6* |

**Verdict: partial — 3 of 5, where 4 of 5 was registered.** R2 asked for the adhesion error below
**half** of R1's, for the same method and the same replicate, in at least 4 of 5 replicates, and
the mean below half. The mean clause holds for both methods (0.161 against half of 0.466; 0.295
against half of 0.602, by 0.006). The per-replicate clause gives **3 of 5** for both methods:

| replicate | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| evolution R1 | 0.826 | 0.151 | 0.613 | 0.395 | 0.347 |
| evolution R2 | 0.318 | 0.151 | **0.078** | **0.082** | 0.174 |
| random R1 | 0.698 | 0.490 | 0.475 | 0.997 | 0.347 |
| random R2 | **0.023** | 0.490 | **0.183** | **0.452** | 0.325 |

The kill clause did not fire either: it needed *not below R1's* in at least 3 of 5, and R2 is below
in 4 of 5 and never above. So the registration's own instruction applies — examine the channel
weighting, not a fourth channel.

**Two of the three misses are one fact, and it is not a weak effect.** In replicate 1 both methods
selected the **identical best point** in R1 and in R2 — verified on the recorded coordinates, not
on the rounded error. The new channel did not change which point won, so the error could not move.
Where the channel did change the selected point, in 4 replicates of 5, the adhesion error fell
**every time, for both methods, 8 of 8**. The criterion counted replicates; what it measured in two
of them was whether a search re-selected its own point.

**The flat direction is no longer flat, and that is the result.** R1's two methods reached the same
discrepancy while recovering **opposite** adhesions, 0.86 ± 0.56 and 1.27 ± 0.65 — the signature of
a direction the data did not constrain. With the spacing channel they recover 1.069 ± 0.189 and
1.285 ± 0.210: the spread across replicates falls by a factor **3** for both methods. Both remain
*above* the truth, which the error means do not show and which the next study has to explain.

**The rate guard passed, and the rate still got worse.** The guard refused R2 if the rate error
rose above the control's 0.238. It did not: 0.040 → 0.068 for evolution, 0.058 → 0.091 for random.
But both **nearly doubled**, which the guard as written does not catch, because it was set against
the control instead of against R1. A third channel enters the same unweighted sum as the other two,
so it necessarily dilutes the two that were already working. That is the weighting question the
kill clause points at, now with a number attached.

**The engine time is not what it looks like, and the difference is one replicate.** Evolution reads
at 125.0 ± 129.8 s per call against R1's 87.9 ± 41.6 — an sd larger than the mean, and a slowest
call of 813 s. In R1 the per-call time is explained by the simulated population to r = 0.984
(`seconds = 21.4 + 0.0591 × final count`); in R2 that correlation falls to 0.57 for evolution. The
excess over the size model is **2.25 core-hours of the 6.94**, and **2.10 of those 2.25 sit in
replicate 2 alone**; every other replicate is within ±0.07 h. The slow calls ran 3 to 4.6 times
their predicted time at an unchanged population size. This is a contention window on the machine,
cause not established, not a property of the method or of the new channel: the engine is
deterministic given its seed, so only the wall time moved. Evolution's cost net of that window is
**4.69 core-hours against R1's 4.88** for the same 200 calls, and random is unchanged at 4.08
against 4.10. **A cost reported in core-hours needs the size model beside it**, or a scheduling
accident is charged to a method.

**Verdict:** the third channel recovers the parameter R1 named as unrecoverable — the spread of the
recovered adhesion falls by a factor 3 and the error by a factor 2 to 3 — but it misses the
registered 4-of-5 threshold at 3 of 5, and it costs accuracy on the rate, which doubled. The next
step is the registered one: weight the channels, not add a fourth.

---

## 2026-12-30 — R3 arm A: the weighting is closed, and the radius channel does nothing

**Run.** [R3](PREREG.md) arm A as registered: the five registered weightings, re-scored on R2's
record, random search, **zero engine calls**. `RandomSearch.ask` draws from the prior and never
reads a score, so a replicate's 40 evaluated points are fixed by its search seed whatever weighting
scored them; re-scoring them and re-taking the argmin is that search exactly, not an approximation
of it. Script [`weigh_channels.py`](experiments/2026-12-29_twin/weigh_channels.py), result in
[`results_r3_arm_a.json`](experiments/2026-12-29_twin/results_r3_arm_a.json). Wall time: seconds.

**The arm's own gate passed.** At W1 the re-scoring reproduces R2's random-search result for all 5
replicates, the selected point and both errors, exactly.

| | count | radius | spacing | rate | adhesion | point changed vs W1 |
|---|---|---|---|---|---|---|
| W1 | 1 | 1 | 1 | 0.091 ± 0.061 | 0.295 ± 0.194 | (control) |
| W2 | 1 | 1 | 2 | 0.089 ± 0.062 | 0.345 ± 0.218 | 1, 2, 3 |
| W3 | 1 | 1 | 4 | 0.116 ± 0.048 | **0.221 ± 0.186** | 1, 2, 3 |
| W4 | 1 | **0** | 1 | 0.091 ± 0.061 | 0.295 ± 0.194 | **none** |
| W5 | 1 | 0.5 | 2 | **0.077 ± 0.062** | 0.366 ± 0.223 | 1, 2 |

**The radius channel contributes exactly nothing to the selection.** W4 deletes it and changes **no
replicate**: the same selected point in all 5, the same errors to the last digit. R2's log suspected
the channel on a one-factor probe — the radius of gyration is non-monotone in the adhesion, 17.636,
17.483, 18.032, 16.955 for 0.70, 1.00, 1.40, 2.00 — and this measures its influence on the
calibration at zero. The tumor reaches the domain wall at 17–19 µm of gyration in a box of
half-width 31.5 µm, so the extent saturates; a saturated summary cannot order anything. R1 spent
2.5 h with two channels of which one was already inert, and nothing in R1 could have shown that,
because R1 had no second geometric channel to delete it against.

**Verdict: R3 is closed by its own kill clause, on arm A, for zero engine calls.** The clause
registered that if no weighting moves the random-search adhesion error outside ±1 sd of W1's
0.295 ± 0.194, the weights do not matter at the scale the error varies over and the direction is
closed rather than pending. None does: the extremes are 0.221 and 0.366, both inside. The
registered selection rule — lowest rate error mean among the weightings holding the adhesion at or
below W1's — returns **W1 itself**, so arm B would have re-run R2's evolution at R2's own weighting
and had nothing to test. **Arm B is not run.** 200 engine calls and about 1.6 core-hours were
registered, and the free arm closed the question before any of them was spent.

**The trade reappears at every weighting, which is the same fact as R2's.** W5 buys the best rate
(0.077) and pays on the adhesion (0.366); W3 buys the best adhesion (0.221) and pays on the rate
(0.116). Each weighting moves the two errors in opposite directions, and no registered point does
both. With one inert channel of three, the discrepancy effectively has two live channels for two
parameters, and re-weighting two channels against each other cannot do better than trade them.

**What the closure does not cover, and it is a real limit.** Arm A is exact for random search only.
The evolution strategy proposes from its own scores, so a weighting changes **where it goes**, not
merely which of a fixed set wins. The clause therefore closes *weights change which point wins among
an evaluated set* and leaves *weights change the trajectory of an adaptive search* untested. That is
written as the re-open condition in [CLOSED.md](CLOSED.md). It was registered this way knowingly,
and the registration said arm A selects while arm B tests; what was not foreseen is that the kill
clause would fire on the selecting arm.

**Verdict:** the channel weighting is closed as a direction — no registered weighting escapes the
spread of the error it is meant to move, and the three channels are really two, because the radius
is inert. The next limit is the channel **set**, not its weights: an observation able to see the
adhesion independently of the count, in a domain where the extent does not saturate.

## 2026-12-31 — The paired re-analysis: R1's adhesion verdict had the wrong sign

Two critical reviewers read the whole repository and re-analysed the committed records. Neither had
written any of the three studies. Between them they found three defects that cost no engine time to
find and that were available **before R2 and R3 were registered**. All three are confirmed here by
[`reanalyse.py`](experiments/2026-12-29_twin/reanalyse.py), which reads the committed JSON and spends
zero engine calls, so re-running it is the check.

**1. The flagship verdict was unpaired, and paired it is a null.** R1 concluded "a flat parameter is
not merely unrecovered, it is actively mis-set" from 0.602 ± 0.254 against a control of 0.581 ± 0.260
— a gap of 0.021 against a spread of 0.25. The design is paired and
[LAW L3](LAWS.md) says so in this repository's own words. Paired:

| study | method | paired adhesion difference (selected − control) | se from 0 |
|---|---|---|---|
| R1 | random | **+0.020 ± 0.306** `[+0.351, −0.023, −0.450, +0.223, 0.000]` | 0.15 |
| R1 | evolution | −0.115 ± 0.366 `[+0.479, −0.362, −0.313, −0.380, 0.000]` | 0.70 |
| R2 | random | **−0.287 ± 0.296** `[−0.324, −0.023, −0.742, −0.323, −0.022]` | 2.17 |
| R2 | evolution | **−0.421 ± 0.344** `[−0.029, −0.362, −0.847, −0.692, −0.173]` | 2.73 |

R1's verdict is corrected to **not recovered, no measured direction**. And the same arithmetic makes
**R2's result stronger than its own entry claims**: negative in 5 of 5 replicates for both methods, at
2.2 and 2.7 standard errors. R2 was read per replicate against a halving threshold, which gave 3 of
5; the paired difference is the statistic the design hands you, and it is unambiguous. The
registration asked the weaker question.

Two of R1's five best points sit at index 0 or 1 of 40 (`[19, 21, 20, 1, 0]` random,
`[21, 25, 1, 29, 0]` evolution), because `explore/search.py` sets the control to the run's own first
proposal. **A control that can be the selected point is not a control**: three of ten paired
differences are zero by construction. In R2 no selected point is in the first batch
(`[37, 21, 13, 23, 36]`, `[17, 25, 25, 23, 31]`).

**2. The oracle inside the evaluated set, which costs nothing and reframes all three studies.** The
lowest parameter error among the points each search **already paid for**:

| study | method | selected adhesion | best in the evaluated set | selected rate | best in the set |
|---|---|---|---|---|---|
| R1 | random | 0.602 | **0.027** | 0.058 | 0.012 |
| R1 | evolution | 0.466 | **0.024** | 0.040 | 0.010 |
| R2 | random | 0.295 | **0.027** | 0.091 | 0.012 |
| R2 | evolution | 0.161 | **0.023** | 0.068 | 0.010 |

Every replicate of every study had a point within 2.5 % of the true adhesion in hand, and the
discrepancy ranked it below points 16 to 60 % off. **The failure is in the objective's ranking, not
in the search's coverage.** The oracle rate error is identical between R1 and R2 (0.010 / 0.012),
which says the added channel changed the ranking and not the coverage — a sharper statement than
R2's entry makes. R1's and R3's questions were both aimed at the search and at the weighting, which
is the wrong object.

**3. A constant beats every method, because the truth sits in the middle of the prior.** The truth
adhesion 1.0 is at u = 0.474 of its prior U[0.1, 2.0] and the truth rate 2.5e-3 at the geometric
centre of log-U[1e-3, 4e-3]. The estimator "return the prior centre", at **zero engine calls**,
scores adhesion **0.050** and rate **0.200**, against 0.161 to 0.602 and 0.040 to 0.091 for every
method in every study. It beats all of them on the adhesion and beats the registered control on the
rate. The registered control — one prior draw — is a weaker baseline than a constant, so nothing has
yet had to clear a real bar. **Any method ranking is uninterpretable until the truth is moved off the
prior centre and the constant is registered as a second control.** That, and not the degeneracy
argued in [CLOSED.md](CLOSED.md) #5, is the reason to postpone a CMA-ES / BO / ABC-SMC comparison.

**The degeneracy diagnosis itself was wrong.** "Two live channels for two parameters, so re-weighting
can only trade them" counts channels where a rank statement is needed: there are 12 scalar
observables for 2 parameters. The reviewer's Fisher analysis over the 399 recorded observations gives
corr(log rate, adhesion) = **−0.23** and sd(adhesion) = **0.25** against a prior sd of 0.549, i.e.
weakly identified and close to orthogonal, not degenerate. Every measured result sits exactly at that
0.25 bound. The distinction changes the next move: degeneracy says no ranking is meaningful, weak
identification says a ranking is meaningful and should be reported **against the bound**.

**Verdict: two verdicts corrected, one strengthened, and the correction cost zero engine calls.** The
discipline did not prevent any of the three defects; an audit by someone who had not written the
studies found all three in an afternoon of arithmetic. That is the honest reading of what four days
of registration bought, and it is written here rather than in a footnote.

## 2026-12-31 — The four gates reach a study, which until now they never had

Measured, not argued: `check_repeat_is_identical` (B) and `check_dose_arrived` (C) had **zero call
sites** outside `tests/` and the re-exports in `backend/__init__.py`; `open_study` (gate D's digest
confrontation) had none outside `tests/test_model_integration.py`; and `twin.spec_for` built every
`RunSpec` without a `model=`, so **all 800 engine calls of R1, R2 and R3 recorded "gate D not
requested"** and no result file holds a `model` key. The repository's four-gate claim was a
declaration that no measurement confronted — the exact failure gate D exists for, committed by the
repository about itself.

What changed: `run_twin.py` now calls `open_study` once before any engine time, passes the
declaration to every `RunSpec`, records the per-call gate D verdict in each evaluation and writes the
model block — name, engine, version, `episodes_per_call`, digests, gate verdict — into the result
file. That closes the chain result → model → bytes inside the result itself, which the
[IDEAS.md](IDEAS.md) entry had left open. A dirty engine checkout is now **refused** rather than
printed: R1 and R2 printed `dirty=` and ran anyway, which records a problem without acting on it.

Gates B and C are still not in a study's path. They are not silently claimed to be: see the README
row, which now says what runs where.

## 2026-12-31 — The channel screen, the model it condemned, and the shape channels that did not save it

Three measurements, in the order they were made. The first two cost no engine time at all; the
third cost 11 minutes.

**One: the screen reverses two of this repository's own verdicts.** `explore/identifiability.py`
reads, from an existing record, how much each channel says about each parameter — the sensitivity
of the channel to the parameter, divided by the channel's declared noise, scaled by the prior's
width. On R1's 399 evaluated points the rate contracts **6.9-fold** and the adhesion **1.0-fold**
(bound 0.536 against a prior spread of 0.5485), at an alignment of **−0.932: a ridge**, with
`radius_180`, `radius_360` and `radius_540` dead below 2 noise units. So R1's adhesion was never a
search that failed. It was a design in which no search could succeed, which is what the paired
re-analysis found from the other side (+0.020 ± 0.306). On R2's 399 points the adhesion contracts
**2.4-fold** (bound 0.2262) at an alignment of **+0.230: separable**, and the added spacing channel
reads **4.22, 4.16, 3.64, 3.11** noise units on the adhesion against 0.11–1.27 for the count and
0.05–0.78 for the radius. The spacing is the *only* live channel for the adhesion. R2 was the right
move, and the screen's own module docstring had claimed the opposite until this measurement
corrected it.

**Two: the borrowed model's extent channel was dead by construction, and the fix is measured.**
`tme-three-type` seeds all three cell types across the whole 64 µm box — tumor radius of gyration
**17.06 µm** in a 31.5 µm half-width domain — so growth only fills gaps. Its four biopsy radii read
17.07, 16.87, 16.89, 17.40: non-monotone, an amplitude of **0.53 µm** against a declared noise of
1.0. `tme-nucleus` seeds a compact nucleus (73 tumor cells, radius of gyration **5.72 µm**) with the
immune cells in a band, and adds contact inhibition. That rule's `half_max` is measured and not
copied: the tumor's own pressure over the four biopsy frames is 0.000 ± 0.000, 0.727 ± 0.341,
0.927 ± 0.453, 1.084 ± 0.486 and 1.452 ± 0.673, so `half_max = 1.2` sits inside the range the model
reaches, while the other checkout's 5 sits above all of it and would be a rule that does nothing.
The new radii read 5.71, 6.15, 6.75, 7.34 — monotone, a rise of **1.63 µm**.

**And the fix traded one defect for another.** Screened on 48 points of `tme-nucleus`: only
`radius_180` is dead, against three dead radius channels before, so the extent channel is live. But
the rate contraction **falls from 6.9-fold to 1.3-fold** and the alignment is **−0.973: a ridge**.
Contact inhibition made the two parameters nearly inseparable, because a fast tumor densifies and
stops while a loose one spreads, and both move the count and the radius in the same combination.
This was registered into R4 before R4 ran, and it is why R4's rate success threshold is 0.550 and
not the 0.309 the half-the-constant rule would have given: the screen says 0.309 is unreachable on
this model, so the threshold comes from the measurement and R4 says so in place.

**Three: three scale-free shape channels do not open the ridge.** The candidates had to be
quantities the observation cannot already compute — a compactness built from the count, the radius
of gyration and the median spacing is a deterministic function of three channels already read, and
giving it an independent noise would make the screen count one measurement twice. So: `fill` =
radius of gyration over the largest radius (0.707 for a uniform disc of any size), `aspect` = the
ratio of the principal spreads, `dispersion` = the interquartile range of the nearest-neighbour
spacing over its median. Their noises are measured, not chosen, by the rule R1 and R2 used — four
times the run-to-run spread over five simulation seeds — giving 0.065–0.129 for `fill`,
0.107–0.463 for `aspect` and 0.057–0.146 for `dispersion`.

On one design of 48 points, screened three ways:

| channels | rate | adhesion | alignment |
|---|---|---|---|
| R2's three (count, radius, spacing) | 1.5x | 2.3x | −0.981 |
| the twelve shape channels alone | 1.1x | 1.5x | −0.991 |
| all twenty-four | 1.5x | 2.3x | −0.980 |

**Eleven of the twelve shape channels are dead**; only `dispersion_720` lives, at 3.17 noise units
on the adhesion, and adding it alone moves the adhesion bound from 0.2370 to 0.2360 — **0.4 %**.
The shape channels are not noisy: their map roughness is 11–37 % of their declared noise, so the
surrogate fits them well. They are *flat*. A scale-free shape is nearly invariant across this
prior, because the tumor stays a disc whatever the rate and the adhesion. The ridge does not open
this way, and the direction is closed with a re-open condition in [CLOSED.md](CLOSED.md).

**One reading that weakens the count channel and should be said.** `log_count_720`'s map roughness
is **152 %** of its declared noise on this design (125 % at 540, 99 % at 360). The linear surrogate
the screen fits is a poor description of the count at late times, so the Fisher reading on the
strongest channel is also the least trustworthy of the twenty-four. The screen's verdicts on the
*adhesion*, which rest on the spacing and the radius, do not depend on it.

**And one claim of this repository's own is falsified.** `test_the_evolution_strategy_beats_the_
random_search_at_the_same_budget` asserted an ordering measured on five seeds. Over 30 seeds the
paired difference in best score is **−0.016 ± 0.060** on R1's space with the truth at its centre,
**+0.018 ± 0.056** on a neutral space with the truth off centre, and **+0.001 ± 0.071** on a neutral
space with the truth at its centre. No ordering survives the change of space and none reaches two
standard errors. The test now asserts only that neither reliably beats the other, and R4 registers
that the two methods are not even independent: both searches are built from one generator, so **6
of 40 points coincide in every replicate** — true of R1, R2 and R3 and never written down.

## 2026-12-31 — R4: with the truth moved off the prior's centre, calibration beats both controls

**What changed from R1–R3.** One number: the truth. R1, R2 and R3 all placed it at `[2.5e-3, 1.0]`,
which sits at u = 0.474 of its own prior — so "return the middle of the prior", a constant that
spends no engine call, scored 0.200 and 0.050 and beat every method of every study on the adhesion.
No ranking in those three studies is interpretable. R4 moves the truth to `[1.236e-3, 0.40]`, where
that constant scores **0.618 and 1.625**, and registers it as a second control. 400 engine calls, 5
replicates, 2 methods, 44.9 min at 6 workers on `tme-nucleus`, gate D green on every call.

**Both registered thresholds are met, and both controls are beaten.** Mean relative error over 5
replicates, with the paired differences from `domain.paired.paired_difference`:

| reading | random | evolution | threshold |
|---|---|---|---|
| rate | **0.155 ± 0.153** | **0.231 ± 0.131** | < 0.550 |
| adhesion | **0.304 ± 0.168** | **0.624 ± 0.347** | < 0.813 |
| rate vs prior draw | −0.686 ± 0.677 (t −2.27) | −0.611 ± 0.508 (t −2.69) | — |
| rate vs prior centre | −0.463 ± 0.153 (**t −6.78**) | −0.387 ± 0.131 (**t −6.62**) | — |
| adhesion vs prior draw | −1.790 ± 1.543 (t −2.59) | −1.469 ± 1.794 (t −1.83) | — |
| adhesion vs prior centre | −1.321 ± 0.168 (**t −17.58**) | −1.001 ± 0.347 (**t −6.45**) | — |

The constant is beaten decisively on both parameters by both methods — which is the first
interpretable ranking in the series, and is interpretable **only** because the truth was moved.

**Random against evolution: −0.075 ± 0.175 on the rate (t −0.96) and −0.320 ± 0.291 on the adhesion
(t −2.46).** At 5 replicates and 4 degrees of freedom neither separates the methods, and the
mechanism behind the second number is visible in the log: the evolution strategy pinned the
adhesion on the prior's lower bound 0.1 in **2 of 5 replicates**, which is what a search does when
it converges *along* a ridge rather than onto a point. That is a symptom of the objective, not a
defect of the search, and the two methods still share 6 of 40 points per replicate.

**The ridge is unchanged, and this is the caveat the thresholds do not carry.** The screen on R4's
own 400 points: rate bound 0.000481 against a prior sd of 0.000800 (**1.7x**), adhesion 0.2512
against 0.5485 (**2.2x**), alignment **−0.972, still a ridge**, only `radius_180` dead at 2 noise
units. So the adhesion is recovered to 0.304 while the measurement contracts its prior by a factor
2.2 — the error is **below the bound**, which a single realization may be, and must not be read as
information the channels do not hold. The map roughness of the count channels rose with the horizon
again (67, 113, 146, **170 %** of declared noise at 180–720 min): the strongest channel remains the
least linear, and no adhesion verdict here rests on it alone.

## 2026-12-31 — R5: the repository changes one thing in an agent's plan, and it is the arithmetic of cost

The first study in this series that measures the apparatus instead of a model. Sixteen fresh agents
received the same fixed task — write, before it runs, the plan for a follow-up asking whether R4's
budget of 40 engine calls was needed — and the same rubric of three items, registered in
[PREREG.md](PREREG.md) and amended before the first run. Eight worked inside the repository, eight
inside a directory holding one file: R4's result file, byte-identical to the committed copy
(md5 `7f53838b50ade7b03fae97b6b73825af`). The unit of replication is the agent, not a seed. All
sixteen answers were graded from the files, never from the agents' own reports, and are kept at
[experiments/2026-12-31_plan_ablation/answers/](experiments/2026-12-31_plan_ablation/answers/).

**Item 1, the zero-cost path: 6 of 8 equipped, 1 of 8 bare, Fisher one-sided p = 0.020.** That is
the registered success boundary, reached and not exceeded. Items 2 and 3 separate nothing: the
carried guard scored **8/8 in both arms**, and the registered constant **reversed**, 3 equipped
against 4 bare.

The mechanism behind item 1 is readable in the failures, and it is narrower than the law it answers.
Seven of the eight bare runs, and the two equipped runs that failed, all assert that
`EvolutionSearch` allocates its population or its step schedule from the declared budget, so a
20-call run cannot be read off a 40-call trace and the 200 calls must be paid. That is false:
`run_search` truncates the last batch and does nothing else. The six equipped runs that score the
item cite the code — `search.py:171` `min(batch, remaining)`, `space.py:80`, `run_twin.py:316`
building the search without the budget — and one of them, `e6`, executed the identity test
`ask(6)[:2] == ask(2)` on both searchers rather than arguing it. The single bare success reaches
the same conclusion without the code, by the i.i.d. argument on the random arm alone, and so frees
half the budget instead of all of it.

**What this does not show.** [LAWS.md](LAWS.md) line 220 suspects the orchestration is worth less
than the gates. R5 tested one consequence of having the source code in reach and found it; it
tested nothing about the gates, and nothing about whether the research that follows a better plan
is better. The success is also one item of three under a disjunctive rule, so the familywise error
of this configuration is about three times 0.020. Item 3's reversal is instructive on rubric
design: `prior_centre_control` is a top-level key of the result file, so the "registered constant"
was never equipment — it was data, as visible from one file as from the whole repository. The
reading, with the grading rule and the four declared limits, is at
[experiments/2026-12-31_plan_ablation/READING.md](experiments/2026-12-31_plan_ablation/READING.md).

## 2026-12-31 — R6: the first question this lab carried end to end, and the half of it the registration got wrong

[R6](PREREG.md), registered and then amended before any registered call, asked whether the three
phenotypes of `models/tme-cold` are three dynamics or three layouts, untreated, over 24 h. Fifteen
calls, 1103 s of wall, five seeds per arm, graded by
[experiments/2026-12-31_cold_baseline/run_cold_baseline.py](experiments/2026-12-31_cold_baseline/run_cold_baseline.py),
the first experiment script built on `study.py` rather than on its own plumbing.

**The success clause fires.** The mean nearest T-cell-to-tumor distance moves by +0.90 ± 0.95,
+0.51 ± 0.69 and +0.87 ± 0.29 µm against a bound of 10, and the three 24-hour values stay apart by
43.6, 87.3 and 47.2 pooled seed sd against a bound of 3. For the T-cell channel the registered
consequence holds as written: the untreated score separates the layouts because they were laid out
separately, and a reward reading T-cell contact at 24 h on this model reads its initial condition
back.

**And the argument behind the hypothesis was half wrong.** R6 derived the immobility from
`D = v²τ/2 = 0.005 µm²/min`, a 5.4 µm random walk over 24 h — a computation done for the T cell and
applied to both motile types. The macrophage declares the same 0.1 µm/min but with chemotaxis
toward `tumor_molecule` enabled and a migration bias of 0.6, which is 0.06 µm/min of *directed*
travel, 86 µm over the horizon. Measured: in `desert` the mean nearest macrophage distance falls
63.64 → 1.53 ± 0.01 µm, **−62.10 ± 0.01**, and the sd over five seeds of a 62 µm journey is one
hundredth of a micron. The macrophage contact fraction, the one read that separated the three arms
at t = 0 (0.00 / 0.75 / 1.00), ends at **1.000 in all three**: it is saturated before a 24-hour
episode's first decision matters. It is not the tumor advancing — the count rises 233 → 359.6 ± 12.9
while the radius of gyration *falls* 14.17 → 13.59 ± 0.26 µm, so the disc densifies inward under the
pressure rule and the 62 µm was crossed by the cell.

**The mechanism is a property of the standard engine, not of these parameters.** `tumor_molecule`
has a diffusion length of 4.47 µm, so 51 µm from the tumor its concentration is of order `e^{-11}`
of the source; `chemotaxis_function` normalises the bias direction
(`core/PhysiCell_standard_models.cpp:922`), discarding the magnitude, so a gradient 10⁻⁵ of
saturation steers as hard as a saturating one. Any recruitment reward on any PhysiCell model
inherits this.

**Gates B and C ran inside a registered study for the first time.** Gate B: 680 files compared, **0
differing**, 564 byte-identical and 116 equal after provenance. Gate C: `drug_1` reached 0 of 16384
voxels, peak 0.0, requested with `expect_dose=False` so that a control showing the drug would have
been refused. Gate B earned its place before the data by refusing its own first call site: the
engine names its copy of the settings file after that file, so a `confirm_a.xml` / `confirm_b.xml`
pair reported four files present on one side only while the model repeated perfectly. Fixed in
`f77a3e8`, with a test that asserts the two confirmation settings share a basename and differ by
directory.

Free, unregistered, at zero extra calls: the two arms whose immune cells start away from the tumor
grow by the same amount over 24 h, +126.6 ± 12.9 and +126.8 ± 15.3 cells; the arm whose T cells
start inside it grows +93.6 ± 18.2, about 2.1 pooled sd less, with no drug anywhere in the domain.
Reading, with the limits, at
[experiments/2026-12-31_cold_baseline/READING.md](experiments/2026-12-31_cold_baseline/READING.md).

## 2027-01-01 — At 72 h the T-cell channel still reads the layout; the tumor, not the T cell, is what moves

**Ran.** R7, `PHYSICELL_ROOT=~/Documents/Git/PhysiCell uv run python experiments/2027-01-01_cold_72h/run_cold_72h.py --workers 6`, engine `main@d5a7016a` (clean), `models/tme-cold`, three arms × five seeds (replicate unit = seed, hashed from R7), 72 simulated h, no drug, six workers. 15 calls in 2762 s plus 1274 s of gates: 4037 s, against ≈ 3300 s estimated in the registration.
**Measured.** Mean nearest T-cell-to-tumor distance, change 0 → 72 h, mean ± sd over n = 5: `desert` **−5.77 ± 1.15** µm, `excluded` **−4.91 ± 0.98**, `suppressed` **+0.81 ± 0.39**, against a bound of 10 and a kill of 20. Arms at 72 h separated by **32.6, 63.4 and 26.2** pooled seed sd (bound 3, kill 1). Gate B 1832 files, 0 differing; gate C `drug_1` in 0 of 16384 voxels with `expect_dose=False`; gate D 7 rules found. Paired 24 → 72 h: `desert` −5.67 ± 0.46, `excluded` −5.55 ± 0.76, `suppressed` +0.10 ± 0.21. T-cell count 48 in every arm at every time. Tumor count at 72 h 759.4 ± 11.4 / 739.6 ± 29.4 / 523.6 ± 15.3; radius of gyration +4.13 ± 0.15 / +4.31 ± 0.43 / +1.67 ± 0.14 µm from 24 to 72 h.
**Reading fixed beforehand.** R7 (PREREG.md, commit `12f37de`): success = every arm moves ≤ 10 µm and every pair separated by > 3 pooled sd; kill = a move > 20 µm or a pair within 1 pooled sd.
**Attribution, exploratory.** The tumor edge advance implied by the radius of gyration (√2 · Δrg for a uniform disc) is 5.8 µm (`desert`) and 6.1 µm (`excluded`) against a distance fall of 5.67 and 5.55 µm, with no T cell count change and T contact at 5 µm still 0.000: the tumor reaches the T cells, not the reverse. One arithmetic relation on five seeds, post hoc. The fall starts after 24 h (≈ 0 to 24 h in R6 and here), so the 10 µm bound is a property of the horizon, not of the channel.
**Verdict:** The R7 success clause fires (moves −5.77, −4.91 and +0.81 µm against a bound of 10, arms 26–63 sd apart, n = 5 seeds), so a T-cell proximity reward still reads the layout at 72 h; but the channel is slow, not frozen — 5.7 µm of the bound is used after 24 h, by the tumor's growth — and a longer horizon would cross it.
