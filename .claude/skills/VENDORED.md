# Vendored skills

Five skills started as **copies** from the owner's earlier repository, taken 2026-12-29. They were
copied rather than retyped because their content is measured: the acceleration ranking, the
diffusion time-step choice, the rules-CSV format and the report layout all come from runs, and
retyping them would have lost the provenance without gaining anything.

| Skill | State here |
|---|---|
| `accelerate-physicell-model` | **adapted**: the skill is now general procedure only — no dated review, no path into a tree that does not exist here. Every measured number moved to `accelerate-physicell-model/reference/measured-numbers.md`, which states the model, the machine and the 1.76x ceiling they sit under |
| `physicell-model-building` | header rewritten, body **generalised** the same way |
| `physigym-rl` | **rewritten** around the contract (hooks, one env per process, which choices are conditions) rather than around one study's arms |
| `rapport-cours` | writes into `reports/<date>/<name>/`, which does **not** exist yet |
| `report-detailed` | companion of the above |

The headers were rewritten first, because a `description:` line saying "on the vroom fork" is what
an agent reads when it selects a skill — so every routed agent was being told the fork is the
engine. The engine is PhysiCell; the fork is its `accelerated` branch and brings only speed.

## What is stale in them, and what to do about it

The ones not yet adapted still name absolute paths of the tree they were written in: a `dt_check` directory, a
reference-model clone, a particular virtual environment, a per-experiment report script. Those
paths are correct **there**. Here the replacement is `agentic_labo/config.py`, the only module that
resolves an engine root ([docs/INTEGRATION.md](../../docs/INTEGRATION.md)).

Until a skill is adapted, read its paths as evidence of where a thing was measured, not as an
instruction about where to find it now. A measured number in them stays valid for **the model it
was measured on** ([LAW L7](../../LAWS.md)) — mostly a 64 µm toy model, which is neither a larger
model nor whatever this repository builds next.

Adapting one is a small commit of its own, and `accelerate-physicell-model` is the worked example of
what "adapted" means here: **the skill states the procedure, a `reference/` file beside it holds the
numbers with the model and machine they were measured on.** A skill that narrates what this owner
did on one model routes an agent toward that model. Keep every number and every "not measured" line
exactly as it is — move them, never delete them.

## The measured content worth knowing before reading them

- `accelerate-physicell-model` carries the December ranking: `dt_diffusion` 0.05–0.1 with
  `exp_strang`, a faster `UniformRandom`, `PHYSICELL_SKIP_ZERO_DRAWS=1`, `PHYSICELL_MECH_VOXEL=5`,
  more environments — each with the correctness check it needs, and a list of rejected items. It
  also has a "Not measured" section, which is the most valuable part of it.
- `physicell-model-building` carries three facts that cost experiments to learn: a fibroblast ring
  does not block a motile CD8 cell mechanically; `attack_rates` only add damage, so death needs a
  rule; the rules CSV v3 has eight columns.
- `physigym-rl` states that the action mode is a Python flag and not an XML setting, that one
  process holds exactly one env, and that a volume-weighted cost term charged a uniform action
  15.9x more than a targeted one — which is why [L6](../../LAWS.md) forbids reweighting it.

## Not vendored

The herc_llm research-protocol skills (`sprint`, `dig`, `prereg`, `logentry`, `triage`) were
**rewritten** for this repository rather than copied: their subject was trading, and the analogy
does not survive contact with a simulator — a backtest is cheap and re-runnable, a calibration
batch is neither. What was kept is their shape, which is the part that made them work.
