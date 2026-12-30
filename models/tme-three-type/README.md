# tme-three-type — a borrowed three-population tumor microenvironment

**Borrowed, not owned.** The data files are read from `<PHYSICELL_ROOT>/config/` and are not
distributed with this repository. Someone who clones this repository cannot reproduce the numbers
measured on it. What is reusable is the protocol, the gates, the searches and the summaries — not
this model.

## What it is

A 2D toy of a tumor microenvironment: three populations (`tumor`, `t_cell`, `macrophage`), five
diffusing substrates (`anti_tumoral_factor`, `pro_tumoral_factor`, `drug_1`, `tumor_molecule`,
`cytokine`), six rules in `cell_rules.csv`, 292 cells placed by `cells.csv`.

Its behaviour is entirely **data**. `custom_modules/custom.cpp` leaves `phenotype_function`,
`custom_function` and `contact_function` as empty stubs, so the XML and the two CSVs are the whole
model. No custom C++ has to be read to know what it does.

## What it is **not**

- Not PhysiCell's stock template or sample project. Calling it that was an error, corrected in
  `PREREG.md`.
- Not a calibrated or defended model. Its parameters are a toy's; the rules have provenance, the
  numbers do not.
- Not a model this repository may modify. Every run reads the checkout; nothing is written back.

## The domain is small, and it changes what can be measured

The box is 63 × 63 µm in x and y, `use_2D=true`. Two consequences were measured, not assumed:

- The tumor reaches the boundary. Its radius of gyration sits at 17–19 µm in a box of half-width
  31.5 µm, so the extent **saturates** and answers an adhesion parameter non-monotonically. This is
  the single factor that reproduces R1's failure to recover the adhesion.
- A cell occupies about 4 µm², so the nearest-neighbour spacing is of order 1.2 µm. A "local
  density" at any radius from 3 to 25 µm is the cell count in disguise, which is why that channel
  was rejected rather than rescued.

## Where its results are

The single append-only log, never a second one here:

- [R1 — the rate is recovered, the adhesion is not](../../RESEARCH_LOG.md#L306)
- The registration and its correction: [`PREREG.md`](../../PREREG.md)
- The design that drove it: [`experiments/2026-12-29_twin/DESIGN.md`](../../experiments/2026-12-29_twin/DESIGN.md)
