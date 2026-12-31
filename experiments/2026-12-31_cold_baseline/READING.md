# R6 — reading

Registered in [PREREG.md](../../PREREG.md) as R6, amended before the first registered run, graded
here against the amended clauses and nothing else. Fifteen calls, 1103 s of wall, five seeds per
arm, 24 simulated hours, no drug. Record: [results_r6.json](results_r6.json).

## The registered answer

**The success clause fires.** In every arm the mean nearest T-cell-to-tumor distance moves by less
than 1 µm over 24 h — **+0.90 ± 0.95**, **+0.51 ± 0.69** and **+0.87 ± 0.29** µm for `desert`,
`excluded` and `suppressed` — against a registered bound of 10 µm. And the three 24-hour values
stay apart by far more than the registered three pooled seed sd:

| pair | gap at 24 h | pooled seed sd | gap in sd |
|---|---|---|---|
| `desert` \| `excluded` | 36.10 µm | 0.83 µm | **43.6** |
| `desert` \| `suppressed` | 61.08 µm | 0.70 µm | **87.3** |
| `excluded` \| `suppressed` | 24.98 µm | 0.53 µm | **47.2** |

The consequence R6 stated before the data existed therefore holds, for the T-cell channel: the
untreated score separates the three layouts because they were laid out separately. `desert` ends at
67.14 ± 0.95 µm, `excluded` at 31.05 ± 0.69, `suppressed` at 6.06 ± 0.29, and each is its own
starting value plus noise (66.25, 30.54, 5.19 at 0 h, all three identical across seeds to the last
digit because the layout is drawn before the seed is used). A reward that reads the T-cell contact
at 24 h on this model reads the initial condition back.

## What the registration got wrong, and the measurement that says so

R6 argued the immobility from the settings: speed 0.1 µm/min and persistence 1 min give
`D = v²τ/2 = 0.005 µm²/min`, so 24 h of random walk is `sqrt(4Dt) = 5.4 µm`. That computation was
done **for the T cell and applied to both motile types**, and for the macrophage it is false. The
macrophage declares the same speed but `chemotaxis enabled` toward `tumor_molecule`, and a
migration bias of 0.6 turns 0.6 × 0.1 = **0.06 µm/min of directed travel**, 86 µm over 24 h. The
measurement:

| arm | macrophage nearest mean, 0 h | 24 h | change |
|---|---|---|---|
| `desert` | 63.64 µm | 1.53 ± 0.01 | **−62.10 ± 0.01** |
| `excluded` | 9.07 µm | 1.54 ± 0.01 | −7.54 ± 0.01 |
| `suppressed` | 1.33 µm | 1.55 ± 0.02 | +0.22 ± 0.02 |

62.10 µm in 1440 min is 0.043 µm/min of net progress against the 0.060 predicted, which is what a
cell travelling at the predicted rate and **arriving** at 17 h looks like; the rule
`macrophage,tumor_molecule,decreases,migration speed` parks it there. The sd over five seeds of a
62 µm journey is **0.01 µm**: this is not a walk that happened to find the tumor, it is a straight
line down a gradient.

Three consequences, none of them registered and all of them measured:

1. **The macrophage contact fraction is dead at 24 h.** It starts at 0.00 / 0.75 / 1.00 — the one
   quantity in this set that separates the arms at t = 0 — and ends at **1.000 in all three**. Any
   reward built on macrophage proximity on this model is saturated before the first decision of a
   24-hour episode is worth taking.
2. **It is not the tumor coming to the cells.** The tumor count rises from 233 to 359.6 ± 12.9, but
   the tumor radius of gyration *falls*, 14.17 → 13.59 ± 0.26 µm. The disc densifies inward under
   the pressure rule instead of advancing a front, so the 62 µm was crossed by the macrophage.
3. **The gradient that steers it is numerically negligible.** `tumor_molecule` has a diffusion
   length `sqrt(D/λ)` of 4.47 µm, so at 51 µm from the tumor edge its concentration is of order
   `e^{-11}` of the source. PhysiCell's `chemotaxis_function` normalises the bias direction
   (`core/PhysiCell_standard_models.cpp:922`), so the magnitude is discarded and a gradient
   10⁻⁵ of saturation steers exactly as hard as a saturating one. The macrophage in `desert`
   navigates 62 µm on a signal no cell could detect. That is a property of the standard chemotaxis
   function, not of this model's parameters, and it will reappear in any recruitment reward.

## The gates

Both confirmation gates ran on this registration, on the `desert` arm, two calls at one thread.

- **Gate B**: 680 files compared, **0 differing**, 564 byte-identical and 116 equal after the
  provenance normalisation (the XML timestamps and the SVG clock footer). The repeat holds.
- **Gate C**: `drug_1` reached **0 of 16384 voxels**, peak 0.0. Requested with `expect_dose=False`,
  so this gate was asked to refuse a control that showed the drug, and it did not have to.
- Gate D ran before the study opened: 6 digests confronted — the settings, the rules and the three
  arms' cell files — 7 rules declared and found, engine `main@d5a7016a`, clean.

Gate B also found a defect in its own first call site and it was fixed before this run, not after:
the engine copies the settings file into every episode directory under that file's basename, so a
confirmation pair named `confirm_a.xml` / `confirm_b.xml` reported four files "present on one side
only" while the model repeated perfectly (commit `f77a3e8`).

## The unregistered read that came free

[IDEAS.md](../../IDEAS.md) asks whether the contact score is a proxy for tumor size. At zero extra
engine calls, per seed:

| arm | tumor count change over 24 h | T-cell contact change | correlation, n = 5 |
|---|---|---|---|
| `desert` | +126.6 ± 12.9 | 0.000 ± 0.000 | none, the column is constant |
| `excluded` | +126.8 ± 15.3 | 0.000 ± 0.000 | none, the column is constant |
| `suppressed` | **+93.6 ± 18.2** | −0.104 ± 0.069 | −0.14 |

The two arms whose immune cells start away from the tumor grow by the same amount, 126.6 and 126.8.
The arm whose T cells start inside it grows **33 cells less**, about 2.1 pooled sd — untreated
killing, with no drug anywhere in the domain, by the `cytokine → apoptosis` rule alone. This is one
unregistered comparison at five seeds and is written here as a read, not a verdict.

## What this does not show

The horizon is 24 h and the clauses are about 24 h. Nothing here says the T-cell channel stays
frozen at 72 h or at 7 days; the macrophage result proves the opposite is possible for a type whose
chemotaxis is on. Nothing here is about a treated arm: gate C confirms there was no drug. And the
separation numbers are large because the seed sd is small, which is itself a property of a model
whose layout is drawn before the seed is consumed — a different initial-condition generator would
put noise in the starting values and shrink every gap in the table above.
