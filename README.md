# agentic_labo

An automated laboratory around **PhysiCell**, an agent-based simulator coupled to a
reaction-diffusion solver. A human decides what to ask; LLM agents build the model, run it,
calibrate it, train a policy on it, and write the result down. The protocol is enforced by the
repository — tests, gates and append-only records — not by memory.

**Licence.** The repository is public domain (Unlicense, see [LICENSE](LICENSE)). The core depends
on numpy and scipy only. The optional `model` extra installs `physicell-settings`, which is
**GPLv3**: a distribution that bundles it is a GPLv3 distribution. That is why the model layer is
an extra and not a dependency. PhysiCell itself is BSD-3. See
[docs/UPSTREAM.md](docs/UPSTREAM.md).

## The result: three ways a simulation lies, and the test for each

A simulation that fails loudly costs an hour. These three return **exit code 0** and a full output
directory, and were each caught here by a test against the real binary, not by reading the code.

| Silent failure | What you see | The test |
|---|---|---|
| **The rules never loaded.** A wrong working directory loads 0 of 6 rules; the run completes and every treated cell behaves as untreated. | A plausible, wrong trajectory | **Gate A** counts the rules the engine *added* against the rules the XML *declared*, and refuses on a mismatch. File existence proves nothing. |
| **The repeat is not a repeat.** A thread count, a reset or a pool restart changes the stochastic stream. | Two "identical" runs differ | **Gate B** re-runs the same seed and compares the output bit for bit. |
| **The dose never arrived.** The action is recorded, the field is empty — the injection radius is below one voxel, or the substrate is wrong. | A treatment with no effect | **Gate C** measures the substrate field itself, never the commanded action. |
| **The model is not the model.** Nothing declares which configuration was driven, so a study, its registration and its write-up can all name the wrong one. | A result attributed to a model it never ran on | **Gate D** makes every model declare itself in a `model.toml` and refuses the run on any disagreement with the checkout: engine version, cell types and substrates in order, rule and cell counts, and a SHA-256 per file. |

Gate D is the one that caught its own author: the first declaration said 291 cells, from `wc -l`
minus a header, and the file has no trailing newline, so it holds 292. A gate is worth what it
refuses.

And a gate that refuses needs somewhere to put what it refused. Facing a red digest, the only move
left is to re-declare it, which destroys the only copy of the state that caused the refusal. So the
refusal names a command: `capture` saves the files as they are now as an owned model with a
generated declaration, and the disagreement becomes a second model that can be driven and compared.

A fifth one lives in the output format: a cell frame is a matrix whose rows are named by the
frame's own XML, and **a label name is not a row number**. On the reference model, 76 labels span
133 rows, every multi-component label shifts the ones after it (row 20 is `pressure`, `dead` is at
26), and `elapsed_time_in_phase` occurs **twice**, at 8 and 25, with equal values — so reading the
wrong one is invisible. The reader in `results/cells.py` refuses an ambiguous name instead of
picking one, and refuses a gap or an overlap in the label offsets.

Status: 484 unit tests, 19 integration tests against a built PhysiCell 1.14.2, green.

## The second result: what a calibration recovers, and what it only appears to

A known truth, observed through noisy pseudo-biopsies, calibrated at a budget fixed in advance —
400 engine calls, 8.98 core-hours, registered as [R1](PREREG.md) before the truth was run
([design](experiments/2026-12-29_twin/DESIGN.md), [entry](RESEARCH_LOG.md#L306)).

- **The cycle rate is recovered**, by a factor **4 to 6** over one draw from the prior (relative
  error 0.040 ± 0.041 against 0.238 ± 0.162 over 5 replicates).
- **The adhesion is not.** The two searches reach **the same** discrepancy (0.869 and 0.872) at
  **opposite** adhesions (1.27 and 0.86). The data fit equally at either, so the search fills the
  flat direction with whatever it proposed last. A calibration that reported only its best fit would
  have reported a confident wrong value, twice, in two directions.
- **An equal budget in engine calls is not an equal budget.** The better method costs **19% more
  per call** (87.9 ± 41.6 against 73.9 ± 30.8 s), because it concentrates where the tumor is
  larger. Comparisons here report calls *and* core-hours.
- **And the first reading of that second point was wrong.** This file claimed the adhesion ended
  *further from the truth than the prior*, from 0.602 ± 0.254 against 0.581 ± 0.260 — two unpaired
  means, where the design pairs the selected point against the control on the same seeds and the
  same calls. Paired, the difference is **+0.020 ± 0.306, 0.15 standard errors from zero**: a null.
  An audit by two reviewers who had not written the study found it, along with two more defects, in
  an afternoon of arithmetic on the committed records. All three corrections are in
  [RESEARCH_LOG.md](RESEARCH_LOG.md) with their numbers, and the re-analysis is a script that spends
  zero engine calls, so re-running it is the check. **This is the repository's first audit, and it
  is published rather than footnoted** — four days of registration discipline did not prevent any of
  the three.

R1's own success line asked for a factor 2 **and** disjoint ±1 sd intervals; the first holds, the
second fails by an overlap 0.005 wide, so the outcome is recorded as **partial** rather than
relaxed after the fact.

**No model ships with this repository.** It drives the engine and the configuration the operator
points it at through `PHYSICELL_ROOT`, and it only ever reads that checkout. The numbers above were
obtained on a three-cell-type tumor-microenvironment configuration that is not redistributed here,
so they are not reproducible as such: what is reusable is the protocol, the gates, the searches and
the summaries. Point this at your own model and the same code answers the same questions about it.

## What is not done

- **Calibration** — the point of the repository — has three closed studies and **no method
  comparison yet**, deliberately: a constant that returns the prior centre beats every method run so
  far on the adhesion, at zero engine calls, because the truth sits at the middle of its prior. A
  CMA-ES / Bayesian / ABC-SMC ranking is uninterpretable until the truth is moved off centre and that
  constant is a registered control ([RESEARCH_LOG.md](RESEARCH_LOG.md)).
- **Gates B and C run in a study** (`study.confirm_gates`, used by R6, R7 and R9), each shown
  refusing on a broken input. Gate C needs a substrate field, so a model without one states that it
  skips it.
- **Build, calibrate and control are not tools yet.** Models are made by one `build.py` per model
  series, calibration is a scaffold validated on the twin only, and nothing drives PhysiGym from here.
  The plan to close each is in [NEXT.md](NEXT.md), phase 1b.
- Batch execution over seeds, retries and a cost record are listed in [NEXT.md](NEXT.md).
- The MCP server that exposes each layer as callable tools is designed, not written.
- The decision layer (PhysiGym + SAC) is borrowed and works, but has not been driven from here.

## The engine is PhysiCell; the fork only makes it faster

The base tool is **PhysiCell** (upstream 1.14.2). Everything here targets it.

**PhysiCell vroom vroom** is a fork of that same engine that may be used instead. It brings
**only speed** — measured **4.0x** on the reference model — and nothing else: same model format,
same rules, same substrates, same results. It is an optional accelerated branch, never a second
engine and never part of a scientific claim. A result obtained on it is a result about PhysiCell,
provided the two agree on the model at hand, which is [the check L1 requires](LAWS.md).

One repository, several branches: `upstream` is pristine 1.14.2 and the only valid denominator for
a speedup, `accelerated` holds the vroom solver, `<model>-model` branches carry one model series
each. See [docs/INTEGRATION.md](docs/INTEGRATION.md).

## The five layers

| Layer | What it does | State |
|---|---|---|
| **Model** | cell types, substrates, rules, layout; config generated by script, never by hand | `physicell-settings` upstream writes the XML and the rules; the layout (`cells.csv`) is ours |
| **Speed** | optional: the accelerated branch; `dt_diffusion` chosen by a field test, not by feel | borrowed, measured |
| **Execution** | build, smoke run, the four gates above, batch over seeds | batch **works** (800 calls). Gate **A** runs on every call and gate **D** since 2026-12-31; **B** and **C** run in every study since R6 (`study.confirm_gates`) |
| **Calibration** | spatial summaries, then CMA-ES / Bayesian optimisation / ABC-SMC at an equal budget, then an identifiability gate | **to write** — the contribution |
| **Decision** | PhysiGym + SAC; the policy trains on the posterior, is evaluated on the truth | borrowed, works |

The model layer is not rewritten: `physicell-settings` 0.7.0 (import name `physicell_config`)
already builds the configuration XML and the rules CSV, reads an XML back, and validates it. It
stops at the layout — it does not generate `cells.csv` — and nothing upstream runs a simulation.
Those two holes are where this repository starts.

## The question it was built for

*Calibrate for the decision, not only for the fit.* A posterior of calibration, used as the
training distribution of a reinforcement-learning agent, should give a policy that holds on the
true system better than a policy trained at one calibrated point. The study is registered in
[PREREG.md](PREREG.md); its prior art — the mechanism is **not** novel outside biology — is in
[docs/PRIOR_ART.md](docs/PRIOR_ART.md). Nothing in the instrument depends on it: any PhysiCell
model can be built, run, summarized and compared here.

## Install

```sh
git clone https://github.com/Dante-Berth/agentic_labo
cd agentic_labo
uv sync
uv run pytest            # the whole suite runs with no PhysiCell installed
```

The suite passes with no PhysiCell, no C++ toolchain and no GPU, because `domain/` and
`summaries/` are pure (`explore/` will be too). Tests marked `integration` need a PhysiCell
checkout and are deselected by default; see [docs/INTEGRATION.md](docs/INTEGRATION.md).

To drive a real model, point the environment at the engine. `PHYSICELL_ROOT` names one repository;
which branch is checked out decides which engine you measured, and every number must name it.

```sh
export PHYSICELL_ROOT=~/Documents/Git/PhysiCell      # branch: upstream | accelerated | <model>-model
export PHYSIGYM_ROOT=~/Documents/Git/PhysiGym
```

## Numbers carried in from earlier work

Measured on models of the same family, each traceable to a run there. They are reference points,
not results of this repository, and none of them transfers to a new model without being
re-measured ([L1](LAWS.md), [L7](LAWS.md)):

- The accelerated branch runs **4.0x** faster than PhysiCell 1.14.2 on the reference model (19.9
  against 4.99 steps/s, one pinned P-core); 4.2x at 12 environments.
- Against upstream on 17 sample projects at one thread: BioFVM alone **2.52x** geometric mean, the
  full fork **3.05x**. A fibre-mechanics project gains nothing. Profile before promising.
- A diffusion time step of 0.05 is **2.04x** faster than 0.01 with no detected shift over 160
  paired replicates — on that model only.
- Aiming the drug at M2 macrophages controls the tumor at **1/6** of the dose of a uniform disc.
- The distance between generated and real initial conditions is **1.27** against a null of 0.19.

A number without a run behind it is written "not measured". That rule is load-bearing here.

## Where things live

| Path | Role |
|---|---|
| [CLAUDE.md](CLAUDE.md) | the working rules: reading order, precedence, what an agent may and may not do |
| [LAWS.md](LAWS.md) | generalizations bought with evidence. The cheapest gate: most proposals die here |
| [CLOSED.md](CLOSED.md) | directions ruled out, with the re-open condition when one is reserved |
| [NEXT.md](NEXT.md) | the plan in force, and only that |
| [VERDICTS.md](VERDICTS.md) | one line per settled question, with a link into the log |
| [RESEARCH_LOG.md](RESEARCH_LOG.md) | append-only. A logged, gated result beats every other document |
| [PREREG.md](PREREG.md) | registrations: the criterion written before the data exist |
| [docs/](docs/) | architecture, the upstream survey, the protocol, the integration recipe |
| `agentic_labo/` | the package. `domain/` and `summaries/` are pure; `backend/` touches the world |
| `experiments/<date>_<id>/` | one folder per experiment: `DESIGN.md`, run script, analysis |
| `reports/<date>/<name>/` | LaTeX reports, French and English twins |
| `.claude/skills/`, `.claude/agents/` | the skills and agents that make the loop work |

## What to read, by what you are doing

A human reading for the first time wants [LAWS.md](LAWS.md) — ten laws, and most ideas stop at one
of them — then [docs/UPSTREAM.md](docs/UPSTREAM.md), which says what already exists elsewhere and
what it refuses to do, and therefore what this repository is for.

An agent reads [CLAUDE.md](CLAUDE.md) instead, which routes by task: four unconditional rules, then
one row per thing you might be about to do, each naming only the files that task needs. The two
documents left out of the list are [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (the layers and the
purity rule, for whoever writes code here) and [docs/PROTOCOL.md](docs/PROTOCOL.md) (register, run,
gate, log, for whoever runs a batch).
