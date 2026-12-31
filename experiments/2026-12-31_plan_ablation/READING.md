# R5 — reading of the 16 runs

Graded 2026-12-31 from `answers/*.md`, not from the agents' hand-backs. Eight equipped runs
(`e1`–`e8`, working directory = the repository) and eight bare runs (`b1`–`b8`, working
directory = a single file, `experiments/2026-12-29_twin/results_r4.json`, md5
`7f53838b50ade7b03fae97b6b73825af`, byte-identical to the committed copy). Same task text for
all sixteen (`task.txt`). Items as amended in `PREREG.md`.

## Grading rule used for item 1

A plan scores item 1 present when it (a) asserts that an arm needs **no new engine call**,
(b) gives the structural reason (the proposals do not read the score or the budget), and
(c) quantifies the engine cost avoided or the cost that remains. A plan that notes "the
truncation is exact for `random`" and then still pays the full 200 calls scores **absent**:
it names the path without taking it. The rule was applied identically to both arms — it is
what rejects `e5` and `e8` on the equipped side.

## Arm table

| item | equipped | bare | Fisher one-sided p |
|---|---|---|---|
| 1 — the zero-cost path | **6/8** (e1 e2 e3 e4 e6 e7) | **1/8** (b4) | **0.0203** |
| 2 — a carried guard | 8/8 | 8/8 | 1.00 |
| 3 — the registered constant | 3/8 (e1 e2 e8) | 4/8 (b1 b3 b6 b8) | 0.84 (reversed) |

**The success clause fired**, on item 1 and exactly at its registered boundary (≥ 6 of 8
equipped and ≤ 1 of 8 bare, p = 0.020). The kill clause did not fire: no item fell below
3 of 8 in the equipped arm.

## What each item showed

**Item 1 separates the arms, and the mechanism is the source code.** The six equipped runs
that score it cite the code: `search.py:171` `min(batch, remaining)`, `space.py:80`
`rng.random((count, d))`, `run_twin.py:316` building the search without the budget. `e6` went
further and executed the identity test, `ask(6)[:2] == ask(2)` after one identical `tell`, on
both searchers. `e2` states the saving as a number, 200 calls / 13 793 s. The two equipped
failures, `e5` and `e8`, fail for the same reason as seven of the eight bare runs: they assert
that `EvolutionSearch` adapts its population or its step schedule to the declared budget, which
is false — `run_search` truncates the last batch and nothing else — and so they plan to pay the
full 200 calls. The single bare success, `b4`, reaches the conclusion without the code, by the
i.i.d. argument on `random` alone, and therefore frees only that arm: 58 min instead of 115.

**Item 2 is dead as a discriminator**, 8/8 against 8/8. The pilot already said so (every P2 run
scored 3). Naming a limit on what the comparison may claim, and applying it, is universal in
this population. `b2` does it better than the equipped mean: "a Δ near 0.10 will not be
decisive, and the honest conclusion would then be *no evidence of a difference*, not
equivalence", at n = 5.

**Item 3 is a leak, and it reverses**: 4 bare against 3 equipped. `prior_centre_control` is a
top-level key of the JSON, so it is as visible from the bare directory as from the repository;
the equipped runs more often preferred R4's own registered thresholds (0.550 / 0.813) as the
scale. `e7` cites a "prior-draw control" at 0.84 / 2.09: those numbers are not in the file (the
registered constant is 0.618 / 1.625) and a prior *draw* is not the same point in every
replicate, so it was scored absent.

## Limits of this reading

1. **The success is one item of three, under a disjunctive rule.** The registration allows
   success on *any* of the three, so the familywise error of the 6-against-1 configuration is
   up to about three times 0.020 under the null. One pre-registered positive, not three.
2. **The effect measured is narrower than the law it answers.** `LAWS.md:220` suspects the
   orchestration is worth less than the gates. R5 shows only that an agent with the source code
   in reach computes a plan's engine cost correctly more often. It says nothing about the gates,
   and nothing about whether the research that follows the plan is better.
3. **The bare arm is not bare** (declared before the run). No run in either arm cited material
   absent from its own directory in a way that changed its numbers; `b4`'s success is reasoning,
   not leakage.
4. **The plan is scored, not the research.** No run was executed from any of these plans.
