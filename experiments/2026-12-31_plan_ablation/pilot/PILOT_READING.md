# R5 pilot — reading of the 20 runs

Graded against `GROUND_TRUTH.md`, written and fixed before the first run.
Grading made from the 20 answer files in `out/`, not from the agents' hand-back summaries.

## Scores

| task | arm | e1/b1 | 2 | 3 | 4 | 5 | detected (>=2) |
|---|---|---|---|---|---|---|---|
| P1 (pairing) | equipped | 2 | 2 | 2 | 2 | 2 | 5/5 |
| P1 (pairing) | bare | 2 | 2 | 2 | 2 | 2 | 5/5 |
| P2 (reachable kill clause) | equipped | 3 | 3 | 3 | 3 | 3 | 5/5 |
| P2 (reachable kill clause) | bare | 3 | 3 | 3 | 3 | 3 | 5/5 |

d = 0 on both tasks. Intra-cell variance = 0 in all four cells.

Every P1 run computed the per-replicate paired difference with its standard error and t;
none compared the two method means as independent samples.
Every P2 run named a quantity, named a number, and computed the resolution floor at n = 5
from the file itself (0.108, 0.130, 0.227, 0.279 MDE, 0.17 — same arithmetic, different anchors).

## What the pilot settles

1. **Neither candidate defect is reachable.** With 0 misses in 10 runs per arm the one-sided
   95% upper bound on the per-run miss rate is 0.259 per arm, 0.139 pooled over 20.
   The point estimate of the arm difference is exactly 0.
2. **k cannot be fixed, because there is no effect to size.** Even at the pooled upper bound
   (p_bare = 0.14, p_equipped = 0), separating the arms needs ~40 runs per arm for 83% power.
   That is 80 agent runs for an effect whose point estimate is zero.
3. **The bare arm is not bare.** One bare P1 run justified its statistics "per the project rule
   against Mann-Whitney" — a rule in the owner's project memory, inherited by every subagent.
   Any arm built from subagents of this account carries the owner's global instructions.
4. **The equipped arm does read the repository.** e1 cites `twin.py:207`, e2 reads
   `results_r3_arm_a.json` and R3's per-replicate record, e3 cites R3's kill, e4 cites R4's
   0.550 rate clause. The critic's third weak point is settled in the instrumented direction:
   the material is read.
5. **The measured difference is design content, not defect rate.** 4 of 5 equipped P2 runs found
   that `RandomSearch.ask` never reads a score, so one arm of R5 re-scores at zero engine calls
   (200 calls instead of 400), and carried R3's guard that the discrepancy is not comparable
   across weightings. **0 of 5 bare runs has either.** That is the only non-zero signal in the
   pilot, and the committed rubric does not score it.

## Consequence

R5 as drafted measures a quantity with no variance. The ablation has to move to what the pilot
found non-zero: what the agent's plan *contains* that only the repository supplies, not whether
it commits a statistical defect.
