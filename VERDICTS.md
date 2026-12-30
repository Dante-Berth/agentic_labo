# Verdicts

One line per settled question, newest first, each pointing into
[RESEARCH_LOG.md](RESEARCH_LOG.md). This file is an index, never a source: if a line here and
the log entry behind it disagree, the log is right.

A verdict earns a line only when a number backs it. "Looks promising" is not a verdict. A
question that was asked and left open gets a line too, marked `OPEN`, so it is not asked a
second time by accident.

| Date | Question | Verdict |
|---|---|---|
| 2026-12-31 | Had the four gates this repository declares ever run in a study? | **No, three of four had not** — B and C have zero call sites outside tests, and all **800** engine calls of R1–R3 recorded "gate D not requested"; no result file held a `model` key. Now wired and proven on one call ([log](RESEARCH_LOG.md)) |
| 2026-12-31 | Does a search at 40 calls beat a constant at zero calls? | **No** — "return the prior centre" scores adhesion **0.050** and rate **0.200** against 0.161–0.602 and 0.040–0.091 for every method in every study; the truth sits at u = 0.474 of its prior. No ranking is interpretable until the truth is moved off centre ([log](RESEARCH_LOG.md)) |
| 2026-12-31 | Is the calibration limited by the search or by the objective's ranking? | **By the ranking** — every replicate of every study already evaluated a point within **2.5 %** of the true adhesion, and the discrepancy ranked it below points 16–60 % off; the oracle rate error is identical in R1 and R2 ([log](RESEARCH_LOG.md)) |
| 2026-12-31 | Does R2's local-packing channel survive a paired test? | **Yes, and more strongly than R2 claimed** — paired adhesion difference −0.287 ± 0.296 (random) and −0.421 ± 0.344 (evolution), negative in **5 of 5** replicates both times; the registered per-replicate halving clause asked the weaker question ([log](RESEARCH_LOG.md)) |
| 2026-12-30 | On a known truth, does a search at 40 calls beat one draw from the prior? | **Partially** — on the cycle rate yes, by a factor **6** (0.040 ± 0.041 against 0.238 ± 0.162) and **4**; but [R1](PREREG.md)'s second clause, disjoint ±1 sd intervals, fails by an overlap **0.005 wide**, so the registered success line is not met ([log L306](RESEARCH_LOG.md#L306)) |
| 2026-12-30 | Is a flat parameter merely unrecovered? | **Unrecovered, with no measured direction** — ~~actively mis-set~~, **corrected 2026-12-31**: the 0.602 ± 0.254 against 0.581 ± 0.260 that said "further from the truth than the prior" is unpaired, and the design is paired. Paired: **+0.020 ± 0.306, 0.15 se from zero**. What survives is the mechanism — the same discrepancy (0.869 / 0.872) at **opposite** adhesions (1.27 / 0.86) ([log L306](RESEARCH_LOG.md#L306), [correction](RESEARCH_LOG.md)) |
| 2026-12-30 | Is an equal budget in engine calls an equal budget? | **No** — the better method costs **19% more per call** (87.9 ± 41.6 against 73.9 ± 30.8 s) because it concentrates near the truth, where the tumor is larger; 4.88 against 4.10 core-hours for the same 200 calls ([log L306](RESEARCH_LOG.md#L306)) |
| 2026-12-29 | Can a per-cell quantity be addressed by row number? | **No** — the index is the running offset, so a 3-wide label shifts every later one (row 20 is `pressure`, `dead` is 26); and `elapsed_time_in_phase` occurs **twice** (8 and 25) with equal values in the frame read, so the name is refused, not guessed ([log L271](RESEARCH_LOG.md#L271)) |
| 2026-12-29 | Is the OpenMP thread count a performance setting or an experimental condition? | **A condition** — one thread against two, same configuration and seed: **114 of 220** output files differ, `final_cells.mat` among them. And the count the engine obeys is `<omp_num_threads>` in the XML, not `OMP_NUM_THREADS` (`main.cpp:91`) ([log L205](RESEARCH_LOG.md#L205)) |
| 2026-12-29 | Can a repeat be gated by comparing bytes? | **Not raw** — 56 of 220 files differ between two runs of one seed, all on provenance (3 XML timestamps, the SVG wall-clock footer); every `.mat`, `.txt` and `.csv` is byte-identical ([log L205](RESEARCH_LOG.md#L205)) |
| 2026-12-29 | Does a wrong working directory fail loudly? | **No** — measured on PhysiCell 1.14.2: exit **0**, **0 of 6** rules added, 4 complete episodes written, one warning on line 223 of 2424. Gate A must count, not test for a file ([log L156](RESEARCH_LOG.md#L156)) |
| 2026-12-29 | Is the M2 → tumor IGF axis sourceable? | The **rule** is, in three tumor types, with a feedback the model lacks; the **rate** is not — no kinetics in any record read ([log L51](RESEARCH_LOG.md#L51)) |
| 2026-12-29 | Does the cold model's `dt_diffusion = 0.1` hold? | `OPEN` — never confirmed; the paired test exists and has not been run to a conclusion ([log L40](RESEARCH_LOG.md#L40)) |
| 2026-12-29 | Which vroom accelerations does `cold-model` carry? | `OPEN` — the two trees have not been compared ([log L45](RESEARCH_LOG.md#L45)) |
| 2026-12-29 | One PhysiCell checkout or four? | **One**, with `upstream` / `accelerated` / `<model>-model` branches; the speedup denominator becomes a branch name instead of a directory name ([log L89](RESEARCH_LOG.md#L89)) |
| 2026-12-29 | Is "posterior instead of point for RL training" novel? | **No** — BayesSim/NPDR/BayRn/DROPO already did it in robotics, DROPO with the point comparison and a misspecified arm; and Ghosh et al. give counterexamples. Open: the ABM regime ([prior art](docs/PRIOR_ART.md), [log L118](RESEARCH_LOG.md#L118)) |
| 2026-12-29 | Does any model-parameter calibration code exist in the trees this repository inherits from? | **No** — no CMA-ES, BO, ABC, `scipy.optimize`, optuna or skopt anywhere; the one file named for calibration calibrates a critic, not the model. Two IC generators and five spatial summaries do exist ([inventory](docs/INVENTORY.md)) |
| 2026-12-30 | Does a local-packing channel recover the adhesion R1 could not? | **Partially** — the spread of the recovered adhesion falls by a factor 3 and the error by 2 to 3, but 3 of 5 replicates where 4 of 5 was registered, and the rate error doubles; two of the three misses are one replicate where both searches re-selected their own R1 point ([log](RESEARCH_LOG.md), [R2](PREREG.md)) |
| 2026-12-30 | Can re-weighting the three channels recover the rate R2 gave back? | **No, and the direction is closed** — no registered weighting moves the adhesion error outside ±1 sd of the control's 0.295 ± 0.194; every weighting trades the two parameters instead. Killed on the free arm, so the 200 registered engine calls were never spent ([log](RESEARCH_LOG.md), [R3](PREREG.md), [closed](CLOSED.md)) |
| 2026-12-30 | Does the radius of gyration contribute anything to the calibration? | **Nothing measurable** — deleting the channel changes no replicate: same selected point in all 5, same errors to the last digit. The tumor saturates the domain at 17–19 µm of gyration in a 31.5 µm half-width box ([log](RESEARCH_LOG.md)) |

## Promoted from here

When a verdict generalizes beyond the run that produced it, it moves to [LAWS.md](LAWS.md) and
the line here keeps a pointer. When a verdict kills a direction, it moves to
[CLOSED.md](CLOSED.md) with its re-open condition. Nothing is deleted from this file.
