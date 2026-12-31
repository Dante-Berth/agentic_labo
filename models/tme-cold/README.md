# tme-cold — a tumor, a barrier, and immune cells that may or may not reach it

**Owned here.** Its three data files are in [`files/`](files/), built by [`build.py`](build.py) and
declared in [`model.toml`](model.toml). The settings XML is a copy of the engine checkout's stock
file with the domain, the voxel and the horizon written into it; the checkout itself is read and
never written.

## What it represents

A 256 µm square of 2D tissue holding a tumor disc of radius 20 µm, 48 T cells and 16 macrophages.
The engine's three cell types, five substrates and seven rules are those of
[`tme-nucleus`](../tme-nucleus/README.md), unchanged. What this model adds is **room**: 64 µm cannot
hold a tumor, a barrier around it and an immune population outside the barrier, and that geometry is
the question [`IDEAS.md`](../../IDEAS.md) asks.

Three initial conditions, declared as variants, differ **only in where the cells are**:

| arm | T cells | macrophages | what it stands for |
| --- | --- | --- | --- |
| `desert` | 70–100 µm | 70–100 µm | immune cells exist and are nowhere near the tumor |
| `excluded` | 40–60 µm | a ring at 26–32 µm | they arrived and something sits between them and it |
| `suppressed` | the rim, 21–28 µm | inside the tumor | they arrived, and the tumor's own signal holds |

Every arm carries the same counts — 233 tumor cells, 48 T cells, 16 macrophages — so a difference
between arms is organisation and not number. `files/cells.csv`, the file the engine reads by
default, is a copy of the `desert` arm.

## What it is not

- **Not a patient, not a dataset, not a calibration.** No parameter here is fitted to data. It is a
  toy built to carry one geometric question.
- **Not a fibroblast barrier.** The engine has no such cell type, so `excluded` uses a ring of 16
  macrophages. Sixteen cells cover about 270 µm of a 180 µm circumference: a T cell crossing the
  ring meets a macrophage, which is not the same thing as a wall. Any reading of `excluded` states
  this.
- **Not a contact-free killing model.** The cytokine's diffusion length is 0.55 µm, under any voxel
  this engine runs, so killing is contact-ranged at a radius of one voxel — 2 µm here, 1 µm in
  `tme-nucleus`. Inherited, not introduced, and stated rather than discovered.
- **Not an M1/M2 model.** `macrophage` is one type with two secretions, driven by the rules.

## Why the voxel is 2 µm

Measured, not chosen. The cost of a domain grows with the voxel count, so a coarse mesh is cheap;
but `tumor_molecule` has a diffusion length of 4.5 µm, and at `dx = 5` the tumor's own signal
collapses into a single voxel, taking the two macrophage rules that read it along ([LAW
L9](../../LAWS.md)). 2 µm is the largest voxel that still resolves it. The surface of size against
voxel is in
[`experiments/2026-12-31_domain_cost/`](../../experiments/2026-12-31_domain_cost/READING.md).

## Results

None here. Every result lives in the single append-only
[`RESEARCH_LOG.md`](../../RESEARCH_LOG.md); a model folder that grew its own would be a second
research log, which this repository has refused once already.
