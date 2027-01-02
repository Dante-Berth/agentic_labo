# Next

The plans in force, and only those. A step that is done leaves this file and its detail goes to
[RESEARCH_LOG.md](RESEARCH_LOG.md). An abandoned plan goes to [CLOSED.md](CLOSED.md) with its
reason. This file stays about one screen.

Created 2026-12-29, from an earlier design note of the owner's.

---

## Phase 1 — the laboratory, calibration first, decision second

### Step 0 — Read what exists · **open**

Read `marcorusc/mcp-biomodelling-servers` (not read; only the parent repository's README,
CHANGELOG and ROADMAP were) and `heberlr/UQ_PhysiCell` (not read). Decide whether to reuse the
upstream specialists or keep this repository's own agents and add servers only. Default: keep
ours, because they already target the engine as it is used here.

**Gate:** [docs/UPSTREAM.md](docs/UPSTREAM.md) names, for each layer, the tool that owns it and
the reason we add anything at all.

### Step 1 — Feasibility on the laptop · **open, blocks everything**

Install `physicell-settings` (0.7.0) and the upstream agentic system (`setup.py`,
`check_isolation.py`), run its worked example when one exists, and test whether a configuration
written by `physicell_config.save_xml` runs on the vroom fork. Pin the versions (agentic system
1.2.1 with servers 2.6.0; `physicell-settings` targets PhysiCell 1.14.2, vroom descends from it).

**Gate:** a generated XML plus rules CSV runs on vroom, or the adapter needed is small and named.
If neither, the engine coupling is reconsidered ([CLOSED #4](CLOSED.md) re-open condition).

### Step 2 — Execution layer · **run, four gates and pinned batch done; retry and cost record open**

Done: `config.py` (the only reader of the environment, records branch and commit),
`backend/run.py` (one working directory per run, the ruleset `<folder>` rewritten to `./config`,
the engine executed with that directory as cwd, the thread count written into the XML because that
is the one the engine obeys, `run.json` written for a void run as well as a passing one),
`backend/gates.py` (gates A, B and C), `results/microenvironment.py` (the substrate field) and
`results/cells.py` (the cell frames, labels read from each frame's own XML).
Each gate was shown refusing against the real binary before it was shown to pass: the wrong
working directory exits **0**, adds **0 of 6** rules and writes four complete episodes
([log L156](RESEARCH_LOG.md#L156)); one thread against two at one seed gives **114 of 220**
differing files; `drug_1` sits at zero in all 3969 voxels of a run with no injection
([log L205](RESEARCH_LOG.md#L205)).

Done since: `backend/batch.py` (pinned cores) and `study.confirm_gates` (gates A–D around a batch).
Still open in this step: retry with a fresh seed, `retries.log`, `cost.csv`.
Expose as MCP tools `physicell_build`,
`physicell_smoke_run`, `physicell_batch`, `physicell_summarize` — last, not first.

The pattern already exists and is not generic: `PhysiCell_cold/exploration/immune_gym/gates.py`
runs four policies × six layouts × two seeds (n = 12) over six pinned cores and prints paired
differences with se and t; `dt_stat.py` does the same for `dt_diffusion`. Both hard-code the
interpreter path, the core list and the model. This step extracts that skeleton, it does not
invent it.

**Gate:** each of the three gates fails on a deliberately broken input, in a test whose name
states the invariant. A gate that has never failed has never been tested. **Held** — and two of
the three failed on an input that was not broken at all: the wrong working directory and the
absence of a control loop are both ordinary configurations. The gate for what is left of this step
is a batch whose per-run cost and retries are readable after it ends, not only during it.

### Step 3 — Calibration layer · **to write, this is the contribution**

Spatial summaries from PhysiCell output (volume, immune density by zone, neighbourhood index, M2
distance), then three methods at an equal simulation budget: CMA-ES, Bayesian optimisation
(BoTorch), ABC-SMC (UQ-PhysiCell). The first two return a point; the third returns a posterior.

**Gate before any RL:** a held-out score, and posterior contraction against the prior. A parameter
the data do not constrain is named, not fixed silently ([LAW L4](LAWS.md)).

**The equal budget is two columns, not one.** Step 4 measured a method that concentrates near the
truth paying **19% more per engine call** than one that samples the whole prior, because the tumor
is larger there (87.9 ± 41.6 against 73.9 ± 30.8 s, 4.88 against 4.10 core-hours for the same 200
calls). Calls alone charge the better method nothing for being better, so every comparison here
reports **calls and core-hours** ([log L306](RESEARCH_LOG.md#L306)).

### Step 4 — Synthetic twin · **well-specified arm done; misspecified arm open**

Done, and it is what [LAW L4](LAWS.md) now rests on:
[`experiments/2026-12-29_twin/`](experiments/2026-12-29_twin/DESIGN.md) ran
[R1](PREREG.md) on a known truth observed through noisy pseudo-biopsies at 180/360/540/720 min —
400 engine calls, 8.98 core-hours. Both searches beat one prior draw on the cycle rate by a factor
4 to 6; neither recovers the adhesion, and random search leaves it **further off than the prior**.
The two methods reach the same discrepancy at opposite adhesions, which is the flat direction
measured ([log L306](RESEARCH_LOG.md#L306)).

Open, in this order:

1. **The misspecified arm** — the same recovery with one rule removed from the truth. Its reading
   is "how much worse than the well-specified case", so it needed that case first; it has it now.
   It needs its own registration before it runs.
2. **A channel that sees the adhesion.** Until one exists, any posterior over this parameter is
   wide for a reason in the data, not in the method, and nothing in step 3 will change that. The
   candidates are in [`summaries/`](agentic_labo/summaries/): a neighbourhood index or a
   pair-distance distribution rather than a radius of gyration whose whole range is one noise unit.

**Gate:** registered before the data exist, per [PREREG.md](PREREG.md). The budget is measured
first on a small model, because ABC-SMC is the expensive one and its cost is **not yet measured**.

### Step 5 — Calibration for the decision · **to write, the result**

Train the policy in three conditions: no calibration, the calibrated point, and parameters drawn
from the posterior at each episode. Evaluate every policy on the truth with the same seeds.

- Main reading: mean return ± sd on the truth, five seeds minimum.
- Second reading: is the ranking of policies kept — does the aimed policy still beat the uniform
  one on the calibrated model as it does on the truth?

**Gate:** the criterion is committed before the runs. The drug penalty and the reward formula do
not move ([LAW L6](LAWS.md)).

### Step 6 — Evaluate the agentic layer · **to write, nobody upstream has done it**

The LLM runs steps 2 to 5 from a prompt; compare its choices — method, budget, gate — against the
ones made by hand. Three measurements, all from logs and never estimated: wall time, human
decisions per experiment, and controls that the reviewer agent found and the unreviewed run
missed.

**Gate:** an ablation. Run three or four tasks with and without the reviewer and the hooks, and
count the conclusions that change after review. Without this the write-up is a report on the use
of an assistant.

---

## Phase 1b — one laboratory for three uses: build, calibrate, control

The laboratory is general. A model is **built** in it, **calibrated** in it and **controlled** in
it (cold tumor to hot tumor is a control problem, not a detour). An audit on 2027-01-02 found the
measuring half done and these four steps without a tool. Order matters: each unblocks the next.

1. **Promote the experiment reader** · after R9 ends, so the running runner is not touched.
   `written_settings`, `read_run`, `_snapshot`, `summarize` and `paired_effects` are copied across
   the twin, R6, R7 and R9 runners, and R7 and R9 import R6's runner by path. They move to
   `study.py` and `summaries/` with tests. **Gate:** a new runner is about 30 lines and no runner
   imports another.
2. **Build as a tool** · wire `physicell_config` (declared, never imported). Authoring operations
   (add a cell type, a substrate, a rule, an attack) return a new model; a validator rule cites each
   failure it prevents. `models/tme-hot/build.py` is the first model rewritten on it.
   **Gate:** its output has the same gate-D digests as the hand-built files, or the difference is
   named.
3. **Control as a tool** · a named intervention (a constant, a rule, a recruitment signal) applied
   to a model series, read as a paired effect on the same seeds, then a policy against the scripted
   baseline through PhysiGym driven from here. The reward and `w_dose` stay frozen. **Gate:** one
   episode of `tme-hot` run through PhysiGym from the laboratory, with gate A on it.
4. **Calibrate beyond the twin** · `calib/` with CMA-ES and ABC-SMC at an equal budget in calls
   **and** core-hours, run on `tme-hot` as well as on the twin. `cma`, `botorch` and
   `uq-physicell` are declared and imported nowhere. **Gate:** a posterior, or the named
   unidentified parameter ([L4](LAWS.md)).
5. **MCP, three tools** (`physicell_run`, `physicell_batch`, `physicell_summarize`) · after step 1.

## Phase 2 — a learned agent model, with PhysiCell as oracle · **deferred**

Open as a question, not as a method: with enough data, can a learned model replace PhysiCell for
control? Generate trajectories under varied dosing **with the actions recorded** — without them
no causal effect is learnable, and real data rarely carry them. Train the learned dynamics, train
a policy inside it, then evaluate that policy in PhysiCell and plot the return against the number
of training trajectories.

Known risks: the policy exploits the learned model's errors; the data must come from varied
policies, not only random ones.

This contradicts a decision taken in an earlier project (agent-based model only, no surrogate),
which stays in force there. Keep the two settings separate; never import a conclusion from one into the other.
[LAWS.md, "Not laws"](LAWS.md).

---

## Owner's decisions pending

| Decision | Why it is the owner's |
|---|---|
| Does this belong in the owner's parent write-up, or is it a separate paper? | The supervisors have not been asked. That project comes first. |
| Keep R for questions whose answer leaves the model (method, law, agent behaviour), and log model-construction checks in a per-model journal without preregistration? | A change of the registration rule. Today R6–R9 are model construction registered like science. |
| Contact upstream? | Outward-facing. The proposal would be an issue describing the executor and calibration modules, then small pull requests. Not done. |
| Real biopsies or synthetic twin first? | Fixes the order of the steps. The recommendation is the synthetic twin, because it depends on no external data access. |
| Licence of anything linked to upstream code | `physicell-settings` and the agentic system are both GPL-3.0; this repository's `LICENSE` is the Unlicense. Reading a generated XML is not linking; `import physicell_config` is. The plan imports it, so this has to be settled before the first release. |
| When to migrate the four PhysiCell trees into one fork with branches | Decided in principle 2026-12-29 ([INTEGRATION.md](docs/INTEGRATION.md)); the trees hold running work, so the move is scheduled by the owner, not by an agent. |

---

## Open from day one, not part of a step

Two claims this repository depends on and has not measured. Both are blocked by
[LAW L1](LAWS.md) until a check passes, so neither may be quoted as a speedup.

| Claim | State | What would settle it |
|---|---|---|
| A larger model's `dt_diffusion = 0.1` | a working value, inherited, never confirmed on that model | a paired study at 0.01, 0.05 and 0.1 run to a conclusion. Elsewhere 0.05 held at 160 paired replicates — a different model, so it does not carry ([L1](LAWS.md), [L7](LAWS.md)). |
| Which accelerations `cold-model` (`d546d2d5`) inherited from vroom `main` (`516fb300`) | untested | `git diff 516fb300 d546d2d5 -- BioFVM/ core/` and a paired steps/s measurement on the same model. Cheaper once the trees are one repository with branches (decided 2026-12-29, [INTEGRATION.md](docs/INTEGRATION.md)): the diff is then a `merge-base`. |
