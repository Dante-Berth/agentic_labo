# Verdicts

One line per settled question, newest first, each pointing into
[RESEARCH_LOG.md](RESEARCH_LOG.md). This file is an index, never a source: if a line here and
the log entry behind it disagree, the log is right.

A verdict earns a line only when a number backs it. "Looks promising" is not a verdict. A
question that was asked and left open gets a line too, marked `OPEN`, so it is not asked a
second time by accident.

| Date | Question | Verdict |
|---|---|---|
| 2026-12-29 | Is the M2 → tumor IGF axis sourceable? | The **rule** is, in three tumor types, with a feedback the model lacks; the **rate** is not — no kinetics in any record read ([log](RESEARCH_LOG.md)) |
| 2026-12-29 | Does the cold model's `dt_diffusion = 0.1` hold? | `OPEN` — never confirmed; the paired test exists and has not been run to a conclusion ([log](RESEARCH_LOG.md)) |
| 2026-12-29 | Which vroom accelerations does `cold-model` carry? | `OPEN` — the two trees have not been compared ([log](RESEARCH_LOG.md)) |
| 2026-12-29 | One PhysiCell checkout or four? | **One**, with `upstream` / `accelerated` / `<model>-model` branches; the speedup denominator becomes a branch name instead of a directory name ([log](RESEARCH_LOG.md)) |

## Promoted from here

When a verdict generalizes beyond the run that produced it, it moves to [LAWS.md](LAWS.md) and
the line here keeps a pointer. When a verdict kills a direction, it moves to
[CLOSED.md](CLOSED.md) with its re-open condition. Nothing is deleted from this file.
