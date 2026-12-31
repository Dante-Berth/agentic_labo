# Cold baseline — are the three cold phenotypes three phenotypes, or three layouts?

Registered as **R6** in [PREREG.md](../../PREREG.md), with an amendment written before the first
registered run. The first of the three measurements [IDEAS.md](../../IDEAS.md) puts before any
control study on a cold tumor.

- [run_cold_baseline.py](run_cold_baseline.py) — the study. Fifteen engine calls: three arms of
  `models/tme-cold` times five seeds, untreated, 24 simulated hours each.
- `results_r6.json` — every number, written by `study.write_record`, provenance stamped by the
  harness.
- [READING.md](READING.md) — what the numbers settle, with the limits.

**Result, in one line:** the success clause fires for the T-cell channel — the mean nearest
T-cell-to-tumor distance moves less than 1 µm in 24 h and the three arms stay 43.6–87.3 pooled seed
sd apart — while the macrophage channel saturates to 1.000 in all three arms, because the macrophage
chemotaxes 62 µm to the tumor. Gate B: 680 files, 0 differing. Gate C: `drug_1` in 0 of 16384
voxels.

## What is new here, for the repository and not for the tumor

**This is the first experiment script built on [`study.py`](../../agentic_labo/study.py).** The two
earlier studies called `open_study` and `run_batch` directly, so the registration check, the output
collision check and gates B and C had no call site outside the tests. Here:

- `open_experiment("R6", …)` refuses a closed registration, an unbuilt or dirty engine checkout, an
  output file that already exists, and a red gate D — before one second of engine time.
- `confirm_gates(…, substrate="drug_1", expect_dose=False)` runs the first arm **twice**, compares
  the two output trees byte for byte (gate B) and measures the drug field (gate C). `expect_dose`
  is how an untreated arm states its intent: a control that shows the drug is refused.
- `write_record` stamps the engine commit, the model digests and gate D's verdict. A study cannot
  write its own provenance.

**Which arm ran is written into the settings XML**, with `set_cells_file`, and every declared arm
travels to every run's `config/`. Before this study, `evaluate` shipped the reference `cells.csv`
alone, which would have given the engine an initial-condition file it could not open — reported by
PhysiCell as zero cells loaded and not as an error.

## The three arms

Identical counts — 233 tumor, 48 T cells, 16 macrophages — identical rules, substrates and
parameters. Only the radial band the immune cells start in differs, which is what makes `desert`
against `excluded` a readable pair.

| arm | T cells start at | macrophages start at |
| --- | --- | --- |
| `desert` | 50.7–80.0 µm from the nearest tumor cell | 51.3–79.0 µm |
| `excluded` | 19.8–41.3 µm | 6.6–12.5 µm |
| `suppressed` | 2.5–9.0 µm | 1.33 µm |

## The pilot, and why it is not pooled

A pilot of the same fifteen calls at **60 simulated minutes** was run first, to test the runner end
to end. It cost 36 s. It also falsified R6's contact clause for a reason R6 had not anticipated —
the contact fraction at 5 µm moved by 0.121 while the cells moved 0.002 µm — and the registration
was amended before any 24-hour run. The amendment is in
[PREREG.md](../../PREREG.md); the pilot's numbers are quoted there and are no part of R6's result.
