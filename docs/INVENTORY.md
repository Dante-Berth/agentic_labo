# What already exists in the inherited trees

Read this before writing anything in `domain/` or `summaries/` (or `explore/`, which is planned). Most of what this
repository needs is already written somewhere in the owner's neighbouring trees (the paths below
are literal, because an agent has to open them) — written once per experiment, hard-coded to that
experiment, and never generalised. The job is
extraction, not invention.

Established 2026-12-29 by a read-only inventory of the three trees (48 tool calls, no run). Paths
are given from each tree's root. Nothing here was executed, so "pure" below means *read from the
source*, not *verified by a test*.

## The three questions this answers

**Does an initial-condition (`cells.csv`) generator exist?** **Yes, two.**

| Where | Shape | Why it matters |
|---|---|---|
| `custom_modules/physigym/physigym/envs/init_conds.py` (447 L, identical copy in both engine trees and 10 model trees) | `generate_initial_condition(csv_path, mode, x_min..y_max, params, seed, matched)` at L334, dispatching over `circular` / `rectangle` / `random` / `network_field` | The only code that actually writes a `cells.csv` (`to_csv`, L376). **Impure only in its last two lines**; everything above is numpy + pandas, so the split into a pure generator and a thin writer is trivial. Carries the known `drop_duplicates(["x","y"])` cell loss at L373 (memory note `weighted-pick-drops-cells-silently`). |
| `exploration/cold_model/gen_layouts.py` (98 L, vroom tree) | `make(i, seed0=1000) -> (rows, meta)`, rows `(x, y, type)`, built from `tumor_mask` + `hex_grid` + `distance_transform_edt` | **Pure.** Returns rows and does *not* write the file — already the shape this repository wants. The better model of the two. |

The XML half of the handshake is `exploration/common.py:103 point_xml_at_ic(tree, root, dst, ic_csv, seed)`.
This is the piece `physicell-settings` does not have ([UPSTREAM.md](UPSTREAM.md)).

**Does a spatial summary beyond counts exist?** **Yes, five, three of them pure.**

| Where | What it computes | Purity |
|---|---|---|
| `exploration/common.py:205 geometry(df_alive)` | per-type centroids, tumor radius of gyration, inter-centroid distance, nearest-neighbour tumor→T-cell mean and p10, fraction of tumor within 3 µm of a T cell | **pure** (DataFrame in, dict out) |
| `exploration/cold_model/analyse.py:8 phi(tumor_xy, cd8_xy, r)` | contact score: fraction of CD8 within `r` of its nearest tumor cell, via `cKDTree` | **pure, and the only one with a unit test** (`analyse.py --test`) |
| `phd/figures/make_ic_divergence.py:76 features(df)` | 18 numbers: per-type centroid, per-axis spread, anisotropy √(ev0/ev1), three inter-population distances | **pure** |
| `phd/experiments/understanding/probe_rollout.py:120 truth()`, `:159 m2_xy()`, `:169 m2_dense()` | M1/M2 split, M2 centroid, distance from the aim to the nearest M2, fraction of M2 and of macrophages inside the dosed disc, centre of the densest M2 group | impure wrapper, pure core |
| `immune_gym/aim_stat.py:15 metrics()`, with the same neighbourhood index re-written in `eval_policy.py:21` and `fidelity.py:34` | macrophages inside the disc, resistant cells within 40 µm of the centre, distance centre → nearest tumor cell | impure; the magic `1600.0` (= 40²) appears three times |

Also present: `common.py:176 m1m2_split` (polarisation by nearest voxel),
`understanding/new_metrics.py:27 coverage` (clipped-disc area by quadrature, **pure**),
`understanding/indicators.py` (edge proximity, distance to tumor centroid, cosine against a
shuffled control), `understanding/probes.py ridge_cv_r2` (grouped-CV decoding probe, **pure**).

**Does model-parameter calibration exist?** **No. Nothing.** Verified by grep across the three
trees: no CMA-ES, no Bayesian optimisation, no ABC, no `scipy.optimize`, no `optuna`, no `skopt`
(the only hits were `cmap`). What exists instead:

- `phd/experiments/critic_stab/calib.py` (64 L, identical copy in the vroom tree) calibrates the
  **SAC critic** against the soft return — `soft_return`, `soft_return_direct`, `episode_summary`
  are pure and are the cleanest code in the corpus. It is not model calibration.
- Hand-run sweeps with an explicit objective J: `immune_gym/dt_stat.py` + `dt_one.py`
  (J = −mean(N/N₀) − 0.25·cost, paired over 12 (layout, seed) pairs), `immune_gym/gates.py`,
  `exploration/dose_driver.py`, `exploration/threshold_sweep_analysis.py`.
- Sensitivity analysis: `exploration/sa_driver.py` + `sa_params.py` + `sa_run.py` (Morris
  screening over the untreated model, repeated across initial conditions). **This is the scaffold
  an optimiser should be grafted onto** — it already fans parameters over workers and collects a
  scalar.

So the calibration layer is genuinely from scratch, and it is the only layer that is.

## The execution layer: 20 scripts, one shape, no abstraction

`PhysiCell_cold/exploration/immune_gym/` holds a complete harness, written per purpose:
`bootstrap_cold.py` (path and `chdir` pinning), `make_config_gym.py` (settings XML),
`immune_env.py` + `sac_env.py` + `train_sac.py` (the RL stack), `gates.py` + `gate_one.py` (4
policies × 6 layouts × 2 seeds = 48 runs on 6 pinned cores, stdout parsed by regex, paired t),
`dt_stat.py` + `dt_one.py` (the same fan-out over `dt_diffusion`), `eval_stat.py` +
`eval_policy.py`, `aim_stat.py`, `fidelity.py` + `fidelity_stat.py` (standalone `main.cpp` against
PhysiGym, per-type counts and two cost integrals, first differing row), `smoke.py`, `timing.py`,
`reset_test.py`, `count_out.py`, `record_policy.py`. The vroom tree mirrors it with
`common.py` / `run_one.py` / `driver.py` and `dt_check/dt_check.py` (410 L: dt admissibility, the
three stability indicators r = D·dt/dx², λ·dt, k·dt, and a field-error test against a Richardson
reference).

Three things to take from reading all of it:

1. **The same core, layout and seed lists are re-typed in every driver** — `(0,2,4,6,8,10)`,
   `range(0,24,4)`, `(1,2)`. One experiment definition would delete most of the duplication, and
   that is what `domain/` is for.
2. **There is no retry anywhere.** The only resilience idiom in 20+ scripts is
   skip-if-output-exists (`aim_stat.py:11`, `run_one.py --resume`). Given that workers segfault on
   reset (memory note `workers-segfault-on-reset`), that is a gap, not a style.
3. **The objective is implemented three times independently** — `immune_env.py:72`, `dt_one.py:19`
   and `fidelity.py:58` each re-derive J with λ = 0.25. Three copies of the thing
   [L6](../LAWS.md) forbids changing. This becomes one function in the calibration layer.

## What this changes in the plan

| Layer | Before this inventory | After |
|---|---|---|
| Initial conditions | assumed to be written | **extract** `gen_layouts.make` (pure) and the pure part of `init_conds.py` |
| Spatial summaries | assumed to be written | **extract** `geometry`, `phi` (with its test), `features`, `coverage` — four pure functions, already written |
| Execution | "to write — nothing upstream runs PhysiCell" | **generalise** 20 working scripts: one experiment definition, one fan-out, retry on segfault |
| Calibration | "to write — the contribution" | confirmed: **nothing exists**; graft onto `sa_driver.py`'s fan-out |
| Objective | — | **unify three copies** before anything is calibrated against it |
