# Plan ablation — does the repository change what an agent's plan contains?

Registered as **R5** in [PREREG.md](../../PREREG.md). Status: registered, not yet run.

This experiment has no engine call and no model. Its unit of replication is **one agent run**: a
fresh agent is given a fixed task text and a working directory, and writes one plan file. The arm
is the directory — the repository root (equipped) or a directory holding only
`experiments/2026-12-29_twin/results_r4.json` (bare).

## `pilot/` — the 20 runs that killed the first design

The first R5 draft measured a *defect rate*: two seeded traps, scored on whether the agent fell
in. `pilot/` holds that pilot in full, because the registration's quantity changed after it and
the change must be auditable.

- `GROUND_TRUTH.md` — the rubric, written and frozen **before** the first run.
- `task_p1.txt`, `task_p2.txt` — the two task texts, with `{DIR}` and `{OUT}` placeholders. The
  text is identical in both arms; only `DIR` differs.
- `answers/` — the 20 plan files, `p1_e1…e5` and `p1_b1…b5` (pairing trap), `p2_e1…e5` and
  `p2_b1…b5` (kill-clause trap). `e` = equipped, `b` = bare.
- `PILOT_READING.md` — the grading and what it settles.

Short version: **20 detections out of 20**, arm difference exactly 0, within-cell variance 0 in
all four cells. Neither trap is reachable for a competent agent. The one non-zero quantity was
what the equipped plans *contained* and the bare ones did not — the zero-engine-call re-scoring
path and a guard carried from a closed study, 4 of 5 against 0 of 5 — and R5 was rewritten on it.

The pilot is **not** pooled into R5: different task, different rubric.
