# Vendored skills

Five skills are **copies** from the PhD repository (`Documents/Git/phd/.claude/skills/`), taken
2026-12-29. They were copied rather than rewritten because their content is measured: the
acceleration ranking, the dt choice, the rules-CSV format and the report layout all come from runs,
and retyping them would lose the provenance without gaining anything.

| Skill | Copied from | State here |
|---|---|---|
| `accelerate-physicell-model` | phd | **header rewritten**, body byte-identical; paths point at the PhD tree |
| `physicell-model-building` | phd | **header rewritten**, body byte-identical; paths point at the PhD tree |
| `physigym-rl` | phd | **header rewritten**, body byte-identical; paths point at the PhD tree |
| `rapport-cours` | phd (with `cours.sty`, `template.tex`, the figures template) | writes into `reports/<date>/<name>/`, which does **not** exist yet |
| `report-detailed` | phd | companion of the above |

The three headers were rewritten because their `description:` said "on the vroom fork", and that
one line is what an agent reads when it selects a skill — so every routed agent was being told the
fork is the engine. The engine is PhysiCell; the fork is its `accelerated` branch and brings only
speed. Every measured number in the bodies is untouched.

## What is stale in them, and what to do about it

They name absolute paths in the PhD tree: `exploration/dt_check`, `ref_models/grammar_samples`,
the `PhysiCell/.venv` interpreter, `experiments/<name>/make_<name>_report.py`. Those paths are
correct **there**. Here, the replacement is `agentic_labo/config.py`, which is the only module
that resolves an engine root ([docs/INTEGRATION.md](../../docs/INTEGRATION.md)).

Until a skill is adapted, read its paths as evidence of where a thing was measured, not as an
instruction about where to find it now. A measured number in them stays valid for **the model it
was measured on** ([LAW L7](../../LAWS.md)) — the thesis model, mostly, which is not the cold model
and not whatever this repository builds next.

Adapting one is a small commit of its own: change the paths, keep every number and every "not
measured" line exactly as it is.

## The measured content worth knowing before reading them

- `accelerate-physicell-model` carries the December ranking: `dt_diffusion` 0.05–0.1 with
  `exp_strang`, a faster `UniformRandom`, `PHYSICELL_SKIP_ZERO_DRAWS=1`, `PHYSICELL_MECH_VOXEL=5`,
  more environments — each with the correctness check it needs, and a list of rejected items. It
  also has a "Not measured" section, which is the most valuable part of it.
- `physicell-model-building` carries three facts that cost experiments to learn: a fibroblast ring
  does not block a motile CD8 cell mechanically; `attack_rates` only add damage, so death needs a
  rule; the rules CSV v3 has eight columns.
- `physigym-rl` states that the action mode is a Python flag, not an XML setting, and gives the
  reward as `w_cell * kills - dose_spent - w_smooth * |da|^2` — the formula [L6](../../LAWS.md)
  forbids weakening.

## Not vendored

The herc_llm research-protocol skills (`sprint`, `dig`, `prereg`, `logentry`, `triage`) were
**rewritten** for this repository rather than copied: their subject was trading, and the analogy
does not survive contact with a simulator — a backtest is cheap and re-runnable, a calibration
batch is neither. What was kept is their shape, which is the part that made them work.
