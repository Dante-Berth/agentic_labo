# What already exists upstream

Read this before writing any code. Most of the pipeline is already written by other people, and
the value of this repository is in the two or three places where it is not. Every line below
that states a capability was read in the source or the documentation on the date given; every
line that states an absence says how the absence was established, because "I did not find it" and
"it is not there" are different claims.

| Layer | Owner upstream | What it refuses to do |
|---|---|---|
| Model definition | `physicell-settings` (marcorusc) | the cell layout; running anything |
| Agent orchestration | `marcorusc/agentic_system` + `mcp-biomodelling-servers` | running PhysiCell; calibrating a spatial model |
| Uncertainty | `heberlr/UQ_PhysiCell` | choosing the summary; calibrating anything by itself |
| Engine | PhysiCell (its `accelerated` branch is the same engine, only faster) | model-specific speed; guaranteeing a dt |
| RL environment | PhysiGym | calibration; everything upstream of the model |

---

## 1. `physicell-settings` — the model layer

`pip install physicell-settings`, import name **`physicell_config`**. Version **0.7.0** on PyPI
(read 2026-12-22). The owner named 0.6.3; pin whichever is used, and record the pin, because the
API moved between minor versions and this package is marked Beta.

Licence **GPL-3.0**. Targets PhysiCell **1.14.2** and Studio 2.48.0. The vroom fork descends from
1.14.2, so the configuration dialect matches — that is a lineage argument, not a measurement, and
step 1 of [NEXT.md](../NEXT.md) turns it into one.

**What it does.** `PhysiCellConfig` carries `.domain`, `.substrates`, `.cell_types`,
`.cell_rules`, `.initial_conditions`, `.physiboss` and `.roadrunner`. It writes the configuration
with `save_xml(path)`, reads an existing one back with `PhysiCellConfig.from_xml(path)` — which is
what makes an existing model importable rather than retypable — and checks itself with
`validate()`. The rules go out separately: `cell_rules.generate_csv(path)` writes the v3 CSV, and
`add_ruleset(name, folder, filename)` registers it in the XML. Two calls, two files, and
forgetting the second is exactly the failure [LAW L2](../LAWS.md) exists for.

**Why `backend/settings.py` exists next to it (decision 2027-01-02).** It is not a second
configuration builder. It edits one value of an *existing* settings file as text (`set_cells_file`,
`set_secretion_rate`, seed, horizon) and leaves every other byte alone, because gate D digests the
file and a round trip through `from_xml` + `save_xml` rewrites the whole file and breaks the digest.
The rule that keeps it honest: it may change a value that is already there, and it raises a typed
error (`SettingNotFoundError`, `SettingAmbiguousError`) on anything else. Creating a cell type, a
substrate or a rule goes through `physicell_config`, and that path is **not yet wired** (the
package is declared as the `model` extra and imported nowhere); it is the first item of NEXT.md
phase 1b.

**Where it stops, and why that matters here.**

- **It does not generate `cells.csv`.** The documentation says to provide one in the format the
  PhysiCell project expects. So the initial condition — the thing whose distance to real tissue
  was measured at 1.27 against a null of 0.19 — is outside its scope entirely. That is this
  repository's first contribution, and a generator for it already exists in an inherited tree.
- **Its geometry helpers write XML that stock PhysiCell does not read.** Treat their output as a
  specification of intent, not as something the engine will honour. Anything geometric goes
  through `cells.csv`.
- **It does not run.** No build, no execution, no batch, no output parsing.

**Therefore.** Do not write a configuration builder. Import this one, wrap it, and add the layout
generator and the executor it does not have. [CLOSED #4](../CLOSED.md) closes the question of
rebuilding the model layer; this is the positive half of that closure.

## 2. `marcorusc/agentic_system` — the orchestration layer

Version 1.2.1 with `mcp-biomodelling-servers` 2.6.0 (read 2026-12-22, from the README, CHANGELOG
and ROADMAP; the server source was **not** read, so the tool list below is reported, not
verified). GPL-3.0.

Its own README states the three limits that define the opening:

- **"It does not run PhysiCell simulations."** It builds and exports a configuration bundle.
  Execution is the user's problem. This is the executor gap.
- **Calibration exists for ODE models only** (BioMASS). There is no spatial calibration, and the
  ROADMAP defers "spatial data as fitting condition" to *Later*. This is the calibration gap, and
  it is the one worth a paper.
- **"No example model or benchmark ships with the repository yet."** Nothing measures whether the
  agentic layer helps. This is the evaluation gap, and step 6 of [NEXT.md](../NEXT.md) is the only
  part of the plan nobody upstream has attempted.

The tool count is **not settled**: the plan this repository came from says 33 tools, the
CHANGELOG for servers 2.6.0 says 36. Count them in the source before quoting either.

## 3. `heberlr/UQ_PhysiCell` — sampling and uncertainty

`pip install uq-physicell`, version 1.2.12. Sobol, LHS and one-at-a-time samplers; quantities of
interest declared as lambdas over `pcdl` DataFrames. It is the right tool for a sensitivity sweep
and for the simulation plumbing of ABC-SMC.

It does not choose the summary statistic, and in a spatial model the summary **is** the inferential
choice ([LAW L8](../LAWS.md)). A volume curve cannot identify a chemotaxis parameter. Picking the
summaries, and then showing which parameters they do and do not constrain, is work this repository
has to do; the sampler is borrowed.

Cost is **not measured**. ABC-SMC over an ABM is the expensive arm of step 3, and until its budget
is measured on a small model the three-method comparison cannot be scheduled honestly.

## 4. The engine, and the speed claims attached to it

The accelerated BioFVM solver (the fork at `516fb300`; here, the `accelerated` branch — see
[INTEGRATION.md](INTEGRATION.md)) measured on one reference model: **4.0x** against pristine PhysiCell 1.14.2 (19.9 against 4.99 gym steps/s, one pinned
P-core, 2026-12-16), 4.2x at twelve environments. Across 17 upstream sample projects at one
thread: BioFVM alone 2.52x geometric mean, the full fork 3.05x — and a fibre-mechanics project
gains nothing at all. The gain is model-dependent. Profile first.

A second model sits in a worktree at `d546d2d5`. **Which of those accelerations it inherited is
untested** — the two trees were never compared, which is the concrete reason this repository
assumes one fork with branches instead. Its `dt_diffusion` is 0.1, a working value inherited and
never confirmed on it; elsewhere 0.05 was validated at 160 paired replicates, which is a different
model and does not carry. Both are open in
[NEXT.md](../NEXT.md) and neither may be quoted as a speedup until [L1](../LAWS.md) is satisfied.

## 5. PhysiGym — the decision layer

Bertin & Bucher. A Gymnasium environment with PhysiCell embedded in C++: `CorePhysiCellEnv` and
`ModelPhysiCellEnv` hooks, SAC training on top. It works, it is ours, and it is where the policy
runs. It starts at an existing model and knows nothing about where that model's parameters came
from — which is precisely the seam this repository is built on.

## 6. Related work, not a dependency

**CellTRIP** (Wang lab) infers single-cell trajectories by multi-agent RL. It was examined as a
possible replacement for PhysiCell and rejected: it produces no proliferation, death or transition
rates, and its time axis is uncalibrated — "a manually chosen timestep".
[CLOSED #1 and #3](../CLOSED.md) carry the reasoning and the re-open condition.

**`msns4/PhysiLearn`** is a name collision, not a data source: it is webcam physics teaching code
and holds no biological data. The repository to not confuse it with is Sergi Aïf's
**PhysiLearning** (RL on PhysiCell). [CLOSED #2](../CLOSED.md).

---

## The three gaps, stated once

1. **No one runs PhysiCell for the agent.** Build, smoke run, batch over seeds, gates, cost
   accounting, retry on a crashed worker.
2. **No one calibrates a spatial model.** Summaries, three methods at an equal budget, and an
   identifiability gate that names the parameters the data do not constrain.
3. **No one has measured whether the agentic layer helps.** An ablation against the same work done
   by hand, read from logs.

Everything else in this repository is plumbing around those three.
