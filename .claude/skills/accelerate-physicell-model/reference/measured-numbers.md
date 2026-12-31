# Measured numbers, and the model they belong to

Every number here was measured on **one** reference model and **one** machine. It is evidence that a
technique can pay, not a prediction of what it will pay elsewhere. The skill itself is general on
purpose; this file is the provenance.

**The model.** A 2D toy: 64 µm domain, 64 × 64 grid, 5 substrates, about 160 cells, driven through a
Python bridge, one decision step every 15 minutes.

**The machine.** i7-13800H, median of 3 or more runs, one pinned performance core, one thread unless
stated.

**The limit of every line below.** The cost model on that model was `R = 27 ms` and
`c = 34 µs` per diffusion sub-step, so an infinitely fast diffusion solver would have given at most
**1.76x**. Any claim above that factor on that model is a claim about something other than diffusion.

## Solver and code changes

| Change | Measured |
|---|---|
| Diffusion rewritten for a structure-of-arrays layout, flat tridiagonal coefficients, split zero/non-zero diffusion lists, lazy layout sync, fused secretion | 16.6 → 10.2 s on a classic run (1.63x) |
| Vectorised 2D line sweeps, Dirichlet voxel cache, contiguous decay for D = 0 | 110.9 → 70.7 ms per step (1.57x) |
| By-reference hot calls, fused sweep, vectorised 3D | 71.6 → 57.0 ms per step (1.26x); 3D 2.7x at one thread |
| Exact mechanics pre-filter on a packed per-voxel copy | 1.04–1.06x on this model (small domain, O(N²) regime) |
| Lazy gradients | 1.09x |
| Removing a one-second sleep after loading cells | reset 1030 → 11–24 ms |
| Raw-buffer substrate getters, binning in numpy, cached KD-tree | image observations 67.2 → 51.0 ms per step |
| CUDA solver on 3D grids | 1.1x at 256K voxels, 1.6x at 2M, 2.0x at 4M; never used by a 2D model |

Net on that model: 110.9 → about 49 ms per step (2.3x); 12 simultaneous environments 37.7 → 73.4
steps/s.

**Across 17 sample projects at one thread**: the diffusion rewrite alone gave a geometric mean of
2.52x (range 1.0–8.8x), the whole set 3.05x. Diffusion-heavy projects gained most (10.5x on one
template); a fibre-mechanics project gained **nothing** (1.0x). This spread is the reason the skill
tells you to profile before promising a factor.

## The three limits, evaluated on that model

- **Diffusion**: `D = 3 µm²/min`, `dx = 1 µm`, so `0.3·dx²/D = 0.1 min`. At the production step
  `dt = 0.01` the diffusion number was `0.03`, a factor 10 under the rule — which is why raising it
  was free.
- **Reactions**: the fastest substance had `r_max = 3.1 /min` after the `V_cell/V_voxel` factor
  (cells 2–3 µm³ in 1 µm³ voxels, so every configured cell rate counted 2–3 times). Analytic error
  of the implicit step at the response time: **1.5% at dt 0.01, 3.8% at dt 0.025, 13.8% at dt 0.1**.
  The reaction limit, not the diffusion one, is what binds on that model.
- **Other clocks**: `dt_mechanics = 0.1`, and the step must divide it exactly.

## The ladder, as measured

1. **Diffusion time step 0.05–0.1 with LOD and an exponential-Strang cell step.** 300 seeds per arm:
   equivalent to dt 0.01, every 95% interval within 0.24 sd. Paired speed against dt 0.01: dt 0.1
   2.50x, dt 0.05 2.11x, dt 0.025 with both options 2.01x. LOD error grows linearly with dt (order
   1.07). ADI became unstable from `r ≈ 5.7`, which excludes it at dt 0.1. An earlier note advising
   0.05–0.1 was based on synthetic tests whose rates were 10x too weak — the admissible limit must
   include `V_cell / V_voxel` (about 3 for 2–3 µm³ cells in 1 µm³ voxels).
2. **Faster uniform generator** (bit-identical): 48 → 35 ns per draw, cell-cell interactions
   12.6 → 8.4 ms, wall −10%.
3. **Skipping zero-probability draws** (different random stream): interactions 13.2 → 2.95 ms.
4. **Mechanics voxel 30 → 5 µm** (largest interaction distance on that model ≈ 2.8 µm): velocity per
   cell 541 → 370 ns. With item 3: wall 55.9 → 39.2 ms (−30%) on one seed; 300-seed study found the
   two equivalent, 1.21x at dt 0.025.
5. **More environments per machine**: scales with physical cores. Asynchronous stepping is reported
   2.8x better than Python subprocesses in the literature, but a singleton-based bridge forces one
   environment per process.

## Rejected, with the reason

- **GPU, MPI, distributed diffusion** on a 4096-voxel grid: it fits in cache, and a kernel launch
  costs about as much as the 34 µs step. A GPU pays only with many environments in one kernel.
- **Parallelising over mechanics voxels**: slower in the published measurement (empty voxels,
  imbalance).
- **Freezing a slow substrate** (D = 0.003 set to 0): 7% error after 15 min, 29% after 240 min.
- **Coarser voxels** (dx 2): changes the model.
- **Exact spectral diffusion**: same accuracy as LOD at dt 0.076 for 5x the cost per step.
  Second-order Crank-Nicolson gained 4% over LOD at dt 0.025.
- **Profile-guided (+0.7%) and link-time (+2.5%) optimisation**: both break the bit-identity diff,
  which is the only cheap correctness check there is.

## Not measured, on any model

Bit-identity above one thread; 3D through a Python bridge; 3D grids with Dirichlet nodes; a
non-vector build; episodes with an order of magnitude more cells; the mechanics pre-filter on a
domain large enough that its voxel does not cover everything.
