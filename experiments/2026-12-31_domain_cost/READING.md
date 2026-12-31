# What a larger domain costs

Measured 2026-12-31, 17 runs, one simulated hour each, one OpenMP thread, pinned to one P core,
234 s of wall in all. `models/tme-nucleus` unchanged: same cells, same rules, only the mesh moves,
and the domain is re-centred on the cells at every size. Numbers in
[results_domain_cost.json](results_domain_cost.json), produced by
[measure_domain_cost.py](measure_domain_cost.py).

Seconds of wall per simulated hour:

| size (µm) | dx = 1 | dx = 2 | dx = 5 | dx = 10 | dx = 20 |
|---|---|---|---|---|---|
| 64 | 5.80 | 4.79 | 4.51 | — | — |
| 128 | 10.37 | 5.85 | 4.69 | 4.52 | — |
| 256 | 39.44 | 11.31 | 5.47 | 4.72 | 4.57 |
| 400 | 86.10 | 24.85 | 6.74 | 5.04 | 4.60 |

## The reading

**The size is almost free; the voxel is what costs.** The surface is one plane in the voxel count:

    seconds per simulated hour ≈ 4.4 + 5.1e-4 × voxels

4.4 s is the floor — the cells, the rules and the process start-up, none of which the mesh touches.
Predicted against measured: 37.8 against 39.44 at 256/1, 85.0 against 86.10 at 400/1. The fit is
read off the two extremes and tested on the rest, not fitted to all 17.

**What this settles for the cold-tumor model.** It needs several hundred µm to hold a barrier
ring, and 400 µm is affordable: at dx = 5 it costs 6.74 s per simulated hour against the current
model's 5.80 at 64 µm and dx = 1, which is **1.16×**. At dx = 2 the same domain is 24.85 s, or
**4.3×**, and at dx = 1 it is 86.10 s, **14.8×**. The domain size is not the decision. `dx` is.

**And `dx` is not free to choose either.** A voxel larger than the diffusion length does not
resolve the gradient it is there to carry ([LAW L9](../../LAWS.md)). So the affordable corner of
this table is a constraint on the substrate, not only on the mesh: at 400 µm with dx = 5, every
substrate whose gradient the model relies on must have a diffusion length above 5 µm, that is
`sqrt(D/λ) > 5`. The drug of the three-type model, at D = 0.3, has a length of 2.45 µm and would
be unresolved on that mesh. A chemokine built to span a 50 µm barrier is resolved comfortably.

The cost measurement and the physics therefore agree on one design: **400 µm, dx = 5, and
substrates chosen so their diffusion length clears the voxel.** That is one claim, not two.

## Limits, declared

- **The cell count is held fixed** at the 64 µm layout's cells. A 400 µm model filled with cells
  pays a cost this table does not contain. The floor term of 4.4 s is where that cost lands, and
  it is the term this measurement says nothing about.
- **One simulated hour.** A long run amortises the start-up differently; the floor is overstated
  for a 50-hour episode and the slope is unchanged.
- **One thread.** Every number here is single-threaded, which is what gate B requires anyway.
- **2D only.** In 3D the voxel count grows as the cube and this plane does not apply at all.
- **One host, one core.** Another machine moves every number; the ratios are what travel.
