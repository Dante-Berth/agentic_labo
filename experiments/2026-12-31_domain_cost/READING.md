# What a larger domain costs

Measured 2026-12-31, 17 calls, one OpenMP thread, pinned to one P core, 229 s of wall.
`models/tme-nucleus` unchanged: same cells, same rules, only the mesh moves, and the domain is
re-centred on the cells at every size. Numbers in
[results_domain_cost.json](results_domain_cost.json), produced by
[measure_domain_cost.py](measure_domain_cost.py), gate D green.

**One call is four episodes.** This checkout's `main.cpp` loops four times, so a call at
`max_time = 60` simulates four hours and not one. The first version of this script divided a call's
wall by one hour and called the quotient "seconds per simulated hour", which overstated the price of
every point here by exactly four. The count is now read out of the output tree with `check_episodes`
and refused if it disagrees with the declaration. `model.toml` carries the field for this reason;
the script read it and ignored it.

**The four episodes are the same episode.** Measured on `models/tme-cold`, three arms, one call
each: the four `final_cells.mat` of a call have one digest, and the three arms have three different
digests. The seed element is re-applied at the start of every episode, so a call repeats one
replicate four times rather than drawing four. **The table below prices one simulated hour of
compute; a planning price per replicate is that number times four**, because three of the four
episodes are discarded. At 256 µm and dx = 2 a 24-hour replicate is therefore 4 × 24 × 3.00 s ≈ 4.8
minutes of wall, not 1.2. Nothing in the table changes — only how many distinct replicates a call
buys, which is one.

Seconds of wall per simulated hour, per episode:

| size (µm) | dx = 1 | dx = 2 | dx = 5 | dx = 10 | dx = 20 |
| --- | --- | --- | --- | --- | --- |
| 64 | 1.49 | 1.19 | 1.13 | — | — |
| 128 | 2.50 | 1.45 | 1.17 | 1.13 | — |
| 256 | 10.08 | 3.00 | 1.34 | 1.17 | 1.13 |
| 400 | 20.11 | 6.11 | 1.68 | 1.26 | 1.15 |

The same measurement per call, which is what an operator waits for: multiply by four. 64/1 is
5.96 s, 256/2 is 12.00 s, 400/1 is 80.45 s.

## The reading

**The size is almost free; the voxel is what costs.** Below about 40 000 voxels the surface is one
plane in the voxel count:

    seconds per simulated episode-hour ≈ 1.1 + 1.2e-4 × voxels

1.1 s is the floor — the cells, the rules and the process start-up, none of which the mesh touches.
The slope is read off 400/1 and predicts 400/2 at 5.8 against 6.11 measured, and 128/1 at 3.0
against 2.50.

**What this settles for the cold-tumor model.** It needs several hundred µm to hold a barrier ring,
and 400 µm is affordable: at dx = 5 it costs 1.68 s per simulated hour against the present model's
1.49 at 64 µm and dx = 1, which is **1.13×**. The same domain at dx = 2 is 6.11 s, **4.1×**, and at
dx = 1 it is 20.11 s, **13.5×**. The domain size is not the decision. `dx` is.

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
decides the size, and 256 µm at dx = 2 costs 3.00 s per simulated hour, **2.0×** the present model,
while 400 µm at the same `dx` costs 6.11 s, **4.1×**. 256 µm holds what the cold model needs — a
tumor disc, a barrier ring around it and an outer immune band all fit inside ±128 µm of the
centre — so the extra 2× buys nothing but margin.

**256 µm, dx = 2.** A 50-hour episode is then about 2.5 minutes of wall and a call — four episodes,
one replicate — about 10 minutes; fifteen calls, that is fifteen replicates, on six workers is about
25 minutes. The 400 µm/dx = 5 corner that the cost table alone would have chosen is the wrong answer,
and the diffusion lengths are the reason.

*Confirmed on the model that was built from this.* `models/tme-cold` at 256 µm and dx = 2, with
297 cells instead of 137, ran one call per arm at 2.6–3.6 s per simulated hour — the same price as
this table's 3.00, with 2.2× the cells. The floor term is where a larger cell count would land, and
at this count it has not landed yet.

## Limits, declared

- **The heavy points are reproducible to about ±25%.** The table was measured three times. The
  light points agree to within 2% every time; 256/1 gave 39.44, then 49.71, then 40.32 s per call,
  and 400/1 gave 86.10, 79.56, then 80.45. Above 40 000 voxels the number is honest at one
  significant figure and no more. Nothing in the design decision turns on that digit: 1.13× against
  13.5× is the comparison, and it survives ±25% on either side.
- **The cell count is held fixed** at the 64 µm layout's cells. A 400 µm model filled with cells
  pays a cost this table does not contain. The floor term of 1.1 s is where that cost lands, and the
  one measurement against it — the cold model above, at 2.2× the cells — did not move it.
- **One simulated hour per episode.** A long run amortises the start-up differently; the floor is
  overstated for a 50-hour episode and the slope is unchanged.
- **One thread**, which is what gate B requires anyway, and **2D only**: in 3D the voxel count
  grows as the cube and this plane does not apply at all.
- **One host, one core.** Another machine moves every number; the ratios are what travel.
