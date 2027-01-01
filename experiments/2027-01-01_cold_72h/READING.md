# R7 — reading

Registered in [PREREG.md](../../PREREG.md) as R7 (commit `12f37de`, before any run). Fifteen calls,
five seeds per arm, 72 simulated hours, no drug, engine `main@d5a7016a` clean. Wall: 4037 s with the
two gate calls (1274 s) — the registration estimated ≈ 3300 s, so the estimate was 22 % short.
Record: [results_r7.json](results_r7.json).

## The registered answer

**The success clause fires.** The mean nearest T-cell-to-tumor distance moves, 0 h → 72 h, by
**−5.77 ± 1.15**, **−4.91 ± 0.98** and **+0.81 ± 0.39** µm (`desert`, `excluded`, `suppressed`;
n = 5 seeds) against a bound of 10 µm and a kill line of 20. The three arms stay apart at 72 h:

| pair | gap at 72 h | pooled seed sd | gap in sd |
|---|---|---|---|
| `desert` \| `excluded` | 34.85 µm | 1.07 | **32.6** |
| `desert` \| `suppressed` | 54.48 µm | 0.86 | **63.4** |
| `excluded` \| `suppressed` | 19.63 µm | 0.75 | **26.2** |

Gates: D (7 rules declared and found), B (1832 files, **0 differing**), C (`drug_1` 0 of 16384
voxels, `expect_dose=False`). So the untreated T-cell score still reads the layout back at 72 h.

## What the clause hides: the channel is not frozen, it is slow and accelerating

The 24 h row repeats R6 (`desert` 66.15 ± 0.71 here against 67.14 ± 0.95 in R6, different seeds;
reference, not pooled). After 24 h the distance starts to fall, in the two arms whose T cells start
outside the tumor:

| arm | 0 h | 24 h | 48 h | 72 h | change 24 → 72 h (paired) |
|---|---|---|---|---|---|
| `desert` | 66.25 | 66.15 ± 0.71 | 64.17 ± 0.88 | 60.48 ± 1.15 | **−5.67 ± 0.46** |
| `excluded` | 30.54 | 31.18 ± 0.61 | 29.42 ± 0.74 | 25.63 ± 0.98 | **−5.55 ± 0.76** |
| `suppressed` | 5.19 | 5.90 ± 0.31 | 6.79 ± 0.30 | 6.00 ± 0.39 | +0.10 ± 0.21 |

Roughly 5.7 µm of the 10 µm bound is used in two days and in the second half of the window, so the
bound is a horizon property: a longer run would cross it.

## Attribution — the tumor, not the T cell (exploratory)

The registration named the tumor front as the confound and asked for the attribution. Nothing in
the T-cell population changes: **48 cells in every arm at every time**, contact at 5 µm still
0.000 in `desert` and `excluded`. The tumor does: count 233 → **759.4 ± 11.4** (`desert`),
739.6 ± 29.4 (`excluded`), 523.6 ± 15.3 (`suppressed`), and its radius of gyration, which *fell* to
13.5 µm at 24 h in R6 and here, rises 24 → 72 h by **+4.13 ± 0.15** and **+4.31 ± 0.43** µm.

Post hoc, and therefore only a consistency check: for a uniform disc the edge sits at √2 · rg, so
a rise of 4.13 µm in rg is a 5.8 µm advance of the edge, against a 5.67 µm fall of the nearest
distance (`desert`); 6.1 against 5.55 (`excluded`). Same size, same time. The tumor came to the T
cells; the T cells did not go to the tumor. In `suppressed` the T cells are already inside, and the
distance does not move (+0.10 ± 0.21).

## Consequences

- R6's conclusion holds at three days: a reward on T-cell proximity at the end of the episode reads
  the initial condition back, **plus** the tumor's own growth, which is a function of the layout
  too (`suppressed` grows +290 cells, the others +506 and +527).
- The 5 µm contact fraction in `suppressed` is non-monotone, 0.58 → 0.45 → 0.40 → 0.53 (sd
  0.05–0.06). It carries no clause, as registered, and reproduces R6's lattice threshold effect.
- Gate and model series unchanged from R6: this is the same series, so R6 is a reference here.

## What this does not show

Nothing beyond 72 h. Nothing treated. The seed sd is small because the layout is drawn before the
seed is used (R6), so the gaps in sd are large by construction. The attribution is one arithmetic
relation on five seeds, not a test. The macrophage was read and carries no clause (saturated at
1.000 from 24 h).
