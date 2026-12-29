# Performance: where the time actually goes

The whole point of this repository is iteration speed, so library choice is a real decision, not a
taste. The rule is: **prefer the native-backed library on the hot path, and measure before
believing it is hot.** [L1](../../LAWS.md) applies to a library swap exactly as it applies to a
solver: a swap counts only if the results match and the ratio was measured on this workload.

## The hot path, in order

| # | Stage | Language today | What a speedup is worth |
|---|---|---|---|
| 1 | The simulator itself | C++ (PhysiCell) | Everything. Measured 4.0x on the `accelerated` branch against `upstream`. A Python change cannot compete with this. |
| 2 | Reading the output of a run | Python (`pcdl` parses one XML + MAT per snapshot) | **The real Python cost and the one nobody measured.** A 24-hour episode writes hundreds of snapshots; an experiment reads thousands of episodes. |
| 3 | Summaries over cell tables | Python (pandas today, numpy where it matters) | Linear in cells × snapshots. `polars` (Rust) and `pyarrow` are the native-backed replacements for pandas here; `scipy.spatial.cKDTree` already is one for neighbour queries. |
| 4 | The optimiser and the RL loop | Python + torch (C++/CUDA inside) | Bounded by stage 1: the simulator dominates by orders of magnitude. |
| 5 | Plots and reports | Python (matplotlib) | **Cold path.** Runs once per result, on data already reduced to a few hundred numbers. |

## What this forbids

- Rewriting stage 5 for speed. Rust-backed matplotlib replacements exist
  ([rustplotlib](https://pypi.org/project/rustplotlib/), [SeraPlot](https://pypi.org/project/seraplot/))
  and advertise 18.7x and "100–8000x" from their own benchmarks, unverified by anyone here. The
  publication figures go through LaTeX and PDF, where matplotlib's pgf output is the reason it is
  used. If plotting ever appears in a profile, replace it then, with the ratio in the log.
- Claiming a library is faster from its README. Stage 2 and stage 3 are where a measurement would
  pay, and neither has been profiled yet.
- Adding a dependency with a compiler in the install path to save a cold-path second.

## What this prescribes

- **Store runs as Parquet, not CSV.** Columnar, typed, compressed, and readable by both `polars`
  and `pandas`. CSV is for `cells.csv`, because PhysiCell reads it.
- **`polars` for the summary layer**, when a summary is written or rewritten. It is Rust, it is
  multi-threaded by default, and its lazy frames fuse the scans that stage 3 does one by one. Do
  not convert working pandas code with no measurement — that is a swap without a ratio.
- **Write a C++ or Rust extension only for stage 1 or stage 2**, and only after a profile names
  it. Stage 1 already has one. Stage 2 is the open candidate: a reader that walks the XML and MAT
  of a snapshot directly into an Arrow table would remove the per-snapshot DataFrame construction.
- **Keep `domain/`, `summaries/` and the planned `explore/` pure.** A native dependency in a pure module makes
  the test suite need a toolchain, which is the cost the purity boundary exists to avoid.

## The first measurement to make

Profile stage 2 on one finished episode: wall time of `pcdl` per snapshot, number of snapshots,
and the fraction of a whole experiment's analysis time it represents. Until that number exists,
every statement on this page about stage 2 is a hypothesis — including the claim that it is the
bottleneck.
