# What a larger domain costs

Measured 2026-12-31, 17 runs, one simulated hour each, one OpenMP thread, pinned to one P core,
235 s of wall. `models/tme-nucleus` unchanged: same cells, same rules, only the mesh moves, and
the domain is re-centred on the cells at every size. Numbers in
[results_domain_cost.json](results_domain_cost.json), produced by
[measure_domain_cost.py](measure_domain_cost.py), gate D green.

Seconds of wall per simulated hour:

| size (µm) | dx = 1 | dx = 2 | dx = 5 | dx = 10 | dx = 20 |
| --- | --- | --- | --- | --- | --- |
| 64 | 5.82 | 4.79 | 4.50 | — | — |
| 128 | 10.14 | 5.84 | 4.67 | 4.51 | — |
| 256 | 49.71 | 10.45 | 5.35 | 4.70 | 4.54 |
| 400 | 79.56 | 24.38 | 6.70 | 5.03 | 4.60 |

## The reading

**The size is almost free; the voxel is what costs.** Below about 40 000 voxels the surface is one
plane in the voxel count:

    seconds per simulated hour ≈ 4.4 + 4.7e-4 × voxels

4.4 s is the floor — the cells, the rules and the process start-up, none of which the mesh touches.
The slope is read off 400/1 and predicts 400/2 at 23.2 against 24.38 measured, and 128/1 at 12.1
against 10.14. Above 40 000 voxels it is unreliable in both directions, which the repeats below
say is noise rather than a second regime.

**What this settles for the cold-tumor model.** It needs several hundred µm to hold a barrier
ring, and 400 µm is affordable: at dx = 5 it costs 6.70 s per simulated hour against the present
model's 5.82 at 64 µm and dx = 1, which is **1.15×**. The same domain at dx = 2 is 24.38 s,
**4.2×**, and at dx = 1 it is 79.56 s, **13.7×**. The domain size is not the decision. `dx` is.

**And `dx` is not free to choose, which rules the cheap corner out.** A voxel larger than the
diffusion length does not resolve the gradient it is there to carry ([LAW L9](../../LAWS.md)), so
the affordable corner of this table is a constraint on the substrates and not only on the mesh.
The five substrates of the owned model, `sqrt(D/λ)`:

| substrate | D | λ | length (µm) |
| --- | --- | --- | --- |
| anti_tumoral_factor | 3 | 0.001 | 54.8 |
| pro_tumoral_factor | 3 | 0.001 | 54.8 |
| tumor_molecule | 2 | 0.1 | 4.5 |
| cytokine | 0.003 | 0.01 | 0.55 |
| drug_1 | 0 | 0.05 | 0 (no diffusion) |

At dx = 5 the tumor's own signal, at 4.5 µm, is confined to a single voxel, and with it the two
macrophage rules that read it. So **dx = 5 is not available to this model**, whatever it costs.
`dx = 2` leaves `tumor_molecule` about two voxels, which is marginal and is the best the parameters
allow. The cytokine, at 0.55 µm, is sub-voxel at every practical `dx` — already true of the
present 64 µm model, where it is what makes killing contact-ranged — and at dx = 2 the kill radius
becomes 2 µm instead of 1 µm. That is a change in the mechanism and has to be declared by any study
using this mesh, not discovered afterwards.

**The design the two together leave.** `dx = 2` is forced by the substrates; the cost table then
decides the size, and 256 µm at dx = 2 costs 10.45 s per simulated hour, **1.8×** the present
model, while 400 µm at the same `dx` costs 24.38 s, **4.2×**. 256 µm holds what the cold model
needs — a tumor disc of radius 40 µm, a barrier ring at 55–70 µm and an outer immune band at
90–120 µm all fit inside ±128 µm of the centre — so the extra 2.3× buys nothing but margin.

**256 µm, dx = 2.** A 50-hour episode is then about 9 minutes of wall, and fifteen of them about
22 minutes on six workers. The 400 µm/dx = 5 corner that the cost table alone would have chosen is
the wrong answer, and the diffusion lengths are the reason.

## Limits, declared

- **The heavy points repeat poorly.** The table was measured twice, once before the script
  requested gate D and once after. The light points agree to within 2%; 256/1 gave 39.44 and then
  49.71, a 26% spread, and 400/1 gave 86.10 and then 79.56, 8%. Above 40 000 voxels the number is
  reproducible to about ±25% on a machine that is doing anything else, so the ratios above are
  honest at one significant figure and no more. Nothing in the design decision turns on that
  digit: 1.15× against 13.7× is the comparison, and it survives ±25% on either side.
- **The cell count is held fixed** at the 64 µm layout's cells. A 400 µm model filled with cells
  pays a cost this table does not contain. The floor term of 4.4 s is where that cost lands, and
  it is the term this measurement says nothing about.
- **One simulated hour.** A long run amortises the start-up differently; the floor is overstated
  for a 50-hour episode and the slope is unchanged.
- **One thread**, which is what gate B requires anyway, and **2D only**: in 3D the voxel count
  grows as the cube and this plane does not apply at all.
- **One host, one core.** Another machine moves every number; the ratios are what travel.
