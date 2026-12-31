---
name: accelerate-physicell-model
description: How to make a PhysiCell model run faster without changing its results — where the time goes, which techniques to try in which order, the correctness check each one needs, and the thread and core placement rules. Use before changing a solver, a diffusion time step, a build flag or a thread setting, and when a model feels slow.
---

# Accelerating a PhysiCell model

Speed is the **only** subject of this skill. A speed change must not move a result; if it does, that
is a bug. Every technique below therefore carries the check that shows it did not.

Two rules govern everything here.

- **Write the correctness check before you time anything.** A faster wrong number is worse than a
  slow right one, and the check is what separates them.
- **A measured factor belongs to the model it was measured on.** Grid size, substrate count, cell
  count and diffusion coefficients each move the profile by more than any technique below. Reusing a
  factor without re-measuring it on the model at hand is a claim, not a measurement.

Numbers measured on one reference model are kept in
[reference/measured-numbers.md](reference/measured-numbers.md), with the machine and the model they
belong to. Read them as evidence of what a technique can give, never as what it will give here.

## Workflow

1. **Measure the baseline.** Idle machine, one pinned physical core, one thread, median of at least
   three runs: `OMP_NUM_THREADS=1 taskset -c 0 ./project config.xml`. Record n, the machine and the
   thread count with the number.
2. **Profile before choosing.** Wall-clock timers around the phases of `update_all_cells`, or a
   SIGPROF sampler. `perf` may be blocked; `callgrind` understates diffusion, because the Thomas
   chains run at low instructions per cycle.
3. **Pick the technique from where the time actually goes**, using the ladder below — not from the
   ladder's order.
4. **Write the correctness check**, then time.
5. **Report** the number with n, the machine, the thread count and the check that passed.

## Where the time goes

Profile a 2D model and the time is usually dominated by diffusion, then cell mechanics, then
gradients; observations and the Python bridge are small but not free. A 3D model with a large grid
inverts nothing but widens the diffusion share further.

The useful quantity is not the share, it is the **cost model**: `step = R + c·n`, where `n` is the
number of diffusion sub-steps per mechanics step, `c` their unit cost and `R` everything else.
Measure `R` and `c` on the model at hand. They bound every diffusion technique: a diffusion solver
made infinitely fast gives at most `(R + c·n) / R`. Measuring that ceiling first is the cheapest way
to avoid optimising something that cannot pay.

## Why the diffusion time step is the first thing to raise

This is the largest free gain on a new model, and the only one justified by the arithmetic of the
solver rather than by a benchmark. **BioFVM integrates both diffusion and the cell reactions
implicitly**, so neither has a stability limit: a larger `dt` costs accuracy and nothing else. A
stability indicator is therefore not the criterion — and this is what most people get wrong, because
an explicit scheme would have a hard limit and this one does not.

Three different things can be the fastest process in the model, and each one gives a limit:

```
dt_max = min( 0.1 / r_max ,  0.3 · dx² / D_max ,  dt_mechanics )
```

The 0.1 and the 0.3 are rules of thumb. What is exact is the error each one controls.

**Limit 1, the reactions.** A cell drives its voxel's density `p` toward a target `T` with secretion
rate `S` and removes it with uptake rate `U`: `dp/dt = S(T − p) − U·p`, advanced implicitly as

```
p_new = (p_old + dt·c·S·T) / (1 + dt·c·(S + U)) ,     c = V_cell / V_voxel
```

so the only quantity that matters is `dt·c·(S+U)`: the size of one jump compared with the cell's own
response time. **The error of the fastest change is about half of `rate · dt`** — linear, with no
threshold. The limit is then

```
r_max = decay + (S + U) · V_cell / V_voxel        ⇒   dt ≤ 0.1 / r_max
```

i.e. at least ten steps inside the fastest response time. The `V_cell / V_voxel` factor is the trap:
it is applied inside BioFVM and not written in the XML, so cells larger than a voxel react several
times harder than the configured rate. A limit derived without it is wrong by that factor, and
synthetic tests that ignore it understate every rate.

**Limit 2, the diffusion.** The implicit LOD step solves a tridiagonal system per direction with
`c1 = D·dt/dx²`, the diffusion number: how far molecules spread per step, in voxels squared. Being
implicit, it is stable for **any** `dt`. What degrades is the accuracy, and it degrades **by spatial
feature width**: at the same diffusion number, a bump three voxels wide suffers orders of magnitude
more error than one thirty voxels wide. This is the whole reason a large `dt` is admissible — a
smooth field is almost free, and the `0.3 · dx² / D_max` rule exists only to protect sharp features.
So the question to ask about a model is not "how large is `dt`" but **"how sharp is the sharpest
feature the field actually carries"**. A model whose gradients are smooth can go far past the rule;
a model with a point source cannot.

**Limit 3, the other clocks.** `dt ≤ dt_mechanics`, and `dt` must divide `dt_mechanics`,
`dt_phenotype` and the decision interval exactly, or the sub-stepping drifts.

**Then validate.** The three limits bound the step; they do not prove the model's own outcome is
unchanged. Accept a value only when admissibility, a field test against a Richardson-extrapolated
reference **and** a paired-seed study on the outcome the model exists for all pass, and name the
validated value in that model's README. Trap: when a decision step lasts `T + dt` minutes, two
values of `dt` give episodes of different durations — compare them in minutes, never in steps.

## The ladder

In the order to try them, each with its correctness check. Item 1 is the section above.

1. **The diffusion time step**, as derived above.
2. **The random number generator and wasted draws.** A faster uniform generator is bit-identical and
   costs nothing to adopt. Skipping draws whose probability is zero or negative obeys the same model
   law but consumes a different random stream, so it needs a paired-seed study, not a diff.
3. **The mechanics interaction voxel.** Shrinking it cuts the neighbour search, and the only
   constraint is that it stay at least as large as the largest interaction distance — about
   `1.25·(r_i + r_j)` for the largest two cells in the model. Set it from that model's own radii;
   the default is not a constant of nature. Mechanics is O(N²) whenever the voxel covers the whole
   domain, which is what happens on a small domain: the gain is therefore largest on a small domain
   and smallest on a large one.
4. **Lazy gradients.** Compute them only when a signal reads them. Bit-identical.
5. **More simulations per machine**, when the work is a sweep, a set of gates or reinforcement
   learning. Throughput scales with physical cores, and this usually beats every solver change
   above. One single-thread process per core, each in its own working directory, because output is
   written relative to the current directory.
6. **A GPU solver**, only for large 3D grids. A grid that fits in cache will lose: a kernel launch
   can cost as much as the whole step it replaces.

Opt-in solvers (alternative cell-step integrators, reciprocal forms, Crank-Nicolson ADI) can pay,
but none of them is bit-identical, and an ADI scheme has a real stability limit in `r = D·dt/dx²`
that a large time step will cross. Each one needs the paired-seed study of item 1.

## Correctness

Match the check to what the change can break.

| Change | Check |
|---|---|
| Diffusion solver, same arithmetic | Same run, diff the fields at one thread; expect agreement to about 1e-14 |
| Mechanics | Keep the original behind an environment variable and diff the two in the same binary; expect exactly 0 |
| Whole program, bit-identical claim | Byte-compare every output file of two runs, or compare per-step hashes of the observation, the reward and the flags |
| Observation code | Per-pixel comparison, plus one full episode A/B |
| Any change that is **not** bit-identical | Paired-seed study on the model's own outcome, with the limit stated: a study over k seeds excludes only differences above some fraction of a standard deviation, and that fraction belongs in the report |
| Timing itself | Interleaved A/B, not A-then-B |

## Threads and placement

- **One simulation on a large grid**: one thread per **physical** performance core, bound
  (`OMP_NUM_THREADS=6 OMP_PROC_BIND=true taskset -c 0,2,4,6,8,10 ./project`), and the same value in
  `<omp_num_threads>`. Never all logical CPUs: hyper-threading gains nothing here. Never efficiency
  cores: on a synchronous vectorised environment they set the pace for everyone.
- **A small grid**: one thread is often fastest. Parallel overhead exceeds the work.
- **Many simulations**: one single-thread process per physical core beats one multi-threaded
  simulation, by a wide margin.
- Keep `schedule(static)`. Dynamic and guided schedules were measurably slower on these loops.
- Do not add `-ffast-math`: it breaks bit-identity, and hand-written vector loops gain nothing.

## Pitfalls

- **Bit-identity holds at one OpenMP thread only.** With more threads, secretion by several cells in
  one voxel is order dependent — upstream too.
- **Compiler details flip the last bit.** Contraction to FMA and x87 scalar paths mean an unrelated
  code change can move a result by 1 ulp. An identity claim is only valid under the same flags.
  Profile-guided optimisation and link-time optimisation were rejected for this reason: a few
  percent is not worth losing the diff check.
- **Rebuild after a header change** if the Makefile has no header dependencies, and reinstall the
  Python extension after changing its source, or the old object keeps running.
- **Pin cores and threads when timing.** Oversubscription, efficiency cores and link-order alignment
  each move a timing by 10% or more — more than most of the techniques above.
- **Upstream may sleep.** Some builds sleep for a second when loading cells from a file; neutralise
  it before timing an upstream baseline, or the baseline is a sleep.
- A threaded model that has never run threaded can segfault intermittently. Do not run one
  unattended.

## What this skill does not cover

Bit-identity above one thread, 3D through a Python bridge, non-vector builds, and any model whose
diffusion time step was inherited from another model instead of validated on its own. Learned
surrogates and reduced models are not accelerations: they change the problem and need their own
validation.
