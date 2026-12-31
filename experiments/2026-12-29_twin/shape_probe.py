"""Does a shape channel open the ridge that `tme-nucleus` left between rate and adhesion?

The channel screen on 48 points of `tme-nucleus` reads the two parameters at an alignment of
-0.973: a ridge. Contact inhibition made the extent channel live and the two parameters nearly
inseparable at the same time, because a fast tumor densifies and stops while a loose one spreads,
and both move the count and the radius in the same combination.

**What a new channel has to be, to be one.** A compactness built from the count, the radius of
gyration and the median spacing is a deterministic function of three quantities the observation
already holds. Declaring it a fourth channel with its own noise would make the screen count the
same measurement twice and report a contraction that no experiment can deliver. The three
candidates here are therefore chosen because the current observation cannot compute them:

- ``fill``     = radius of gyration / largest distance to the centroid. Scale-free: exactly
                 1/sqrt(2) = 0.707 for a uniform disc of any size. It falls when the tumor keeps a
                 core and sheds stragglers. It needs the largest radius, which is not observed.
- ``aspect``   = the ratio of the principal spreads, at least 1. Scale-free, and the second moment
                 matrix is not observed.
- ``dispersion`` = interquartile range of the nearest-neighbour spacing / its median. Scale-free,
                 and the observation holds the median only.

**This probe changes no registration.** R4 is registered on the count, radius and spacing channels
and runs on those. Nothing here enters the discrepancy. A channel that opens the ridge enters a
later registration, with the noise rule R1 and R2 used: about four times the run-to-run spread over
simulation seeds, measured here and not chosen.

    uv run python experiments/2026-12-29_twin/shape_probe.py --work /somewhere/with/space
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from twin import (  # noqa: E402
    BIOPSIES,
    EPISODE,
    TUMOR,
    frame_times,
    spec_for,
    written_settings,
)

from agentic_labo.backend.batch import run_batch  # noqa: E402
from agentic_labo.backend.model import open_study, resolve_files  # noqa: E402
from agentic_labo.config import engine  # noqa: E402
from agentic_labo.explore import Parameter, Space, screen_channels  # noqa: E402
from agentic_labo.results.cells import cell_frames, cell_type_names, read_cells  # noqa: E402
from agentic_labo.summaries import anisotropy, neighbor_spacing, radius_of_gyration  # noqa: E402

# R1's prior and R1's simulation seed. The space is the one every registration has used.
SPACE = Space(
    (
        Parameter(name="rate", low=1.0e-3, high=4.0e-3, log=True),
        Parameter(name="adhesion", low=0.1, high=2.0),
    )
)
TRUTH = np.array([2.5e-3, 1.0])
SEED_REPEATS = (5, 6, 7, 8, 9)                      # for the noise rule, not for the design
SHAPES = ("fill", "aspect", "dispersion")

# The three channels R2 declared, carried so the screen compares like with like.
CARRIED_NOISE = {
    **{f"log_count_{int(t)}": 0.1 for t in BIOPSIES},
    **{f"radius_{int(t)}": 1.0 for t in BIOPSIES},
    **{f"spacing_{int(t)}": 0.05 for t in BIOPSIES},
}


def shape_of(xy: np.ndarray) -> dict[str, float]:
    """The three scale-free readings, from the tumor cells of one frame."""
    if len(xy) < 3:
        return {name: float("nan") for name in SHAPES}
    centre = xy.mean(axis=0)
    reach = float(np.max(np.linalg.norm(xy - centre, axis=1)))
    gyration = float(radius_of_gyration(xy))
    spacing = neighbor_spacing(xy)
    median = float(np.median(spacing)) if len(spacing) else float("nan")
    low, high = (np.percentile(spacing, [25, 75]) if len(spacing) else (np.nan, np.nan))
    return {
        "fill": gyration / reach if reach > 0 else float("nan"),
        "aspect": float(anisotropy(xy)),
        "dispersion": float(high - low) / median if median and median > 0 else float("nan"),
    }


def read_all(run_directory: Path, settings_xml: Path) -> dict[str, float]:
    """Every channel of one run: the three R2 declared, and the three this probe is testing."""
    types = cell_type_names(settings_xml.read_text())
    frames = cell_frames(run_directory / "output" / EPISODE)
    available = frame_times(frames)
    row: dict[str, float] = {}
    for moment in BIOPSIES:
        # Matched on the declared time, as `twin.observe` does. A biopsy that is not there raises:
        # it is not a biopsy of zero cells, and it is not the neighbouring frame either.
        matching = [
            frame for frame, found in zip(frames, available, strict=True)
            if abs(found - moment) < 1e-6
        ]
        if len(matching) != 1:
            raise ValueError(
                f"{len(matching)} frames at t={moment} min in {run_directory}; it holds {available}"
            )
        cells = read_cells(matching[0], types=types)
        mask = cells.of_type(TUMOR)
        xy = np.column_stack((cells.x[mask], cells.y[mask]))
        row[f"log_count_{int(moment)}"] = float(np.log(max(mask.sum(), 1)))
        row[f"radius_{int(moment)}"] = float(radius_of_gyration(xy))
        spacing = neighbor_spacing(xy)
        row[f"spacing_{int(moment)}"] = float(np.median(spacing)) if len(spacing) else float("nan")
        for name, value in shape_of(xy).items():
            row[f"{name}_{int(moment)}"] = value
    return row


def run_points(
    points: np.ndarray,
    *,
    found,
    work: Path,
    stock: tuple[Path, Path, Path],
    model,
    workers: int,
    timeout: float,
    tag: str,
    seeds: np.ndarray | None = None,
) -> list[dict]:
    """One batch of engine calls, each read into the full channel set. Frames are dropped after."""
    settings_xml, rules_csv, cells_csv = stock
    specs, prepared = [], []
    for index, (rate, adhesion) in enumerate(np.atleast_2d(points)):
        name = f"{tag}_{index:03d}"
        seed = int(seeds[index]) if seeds is not None else 5
        written = written_settings(
            settings_xml,
            work / "inputs" / f"{name}.xml",
            rate=float(rate),
            adhesion=float(adhesion),
            seed=seed,
        )
        specs.append(
            spec_for(
                name,
                directory=work / "runs" / name,
                settings_xml=written,
                rules_csv=rules_csv,
                cells_csv=cells_csv,
                model=model,
            )
        )
        prepared.append((name, written, float(rate), float(adhesion), seed))

    report = run_batch(found, specs, workers=workers, timeout=timeout, record=work / "cost.csv")
    rows = []
    for entry, (name, written, rate, adhesion, seed) in zip(report.entries, prepared, strict=True):
        channels = None
        if entry.ok:
            try:
                channels = read_all(Path(entry.result.directory), written)
            except Exception as unreadable:
                print(f"  {name}: unreadable ({unreadable})", flush=True)
        rows.append(
            {
                "name": name,
                "rate": rate,
                "adhesion": adhesion,
                "seed": seed,
                "ok": entry.ok and channels is not None,
                "channels": channels,
            }
        )
    for spec in specs:
        shutil.rmtree(spec.directory / "output", ignore_errors=True)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--budget", type=int, default=48, help="design points drawn from the prior")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--model", default="tme-nucleus")
    parser.add_argument("--seed", type=int, default=4242, help="the design's own seed")
    parser.add_argument("--out", type=Path, default=None)
    arguments = parser.parse_args()

    found = engine()
    print(f"engine {found.branch}@{found.commit} dirty={found.dirty}", flush=True)
    declaration, report = open_study(
        arguments.model, engine=found, models_root=HERE.parents[1] / "models"
    )
    print(
        f"gate D: {declaration.name} [physicell {report.found_engine_version}], "
        f"{len(report.found_digests)} digest(s) confronted, "
        f"{report.found_rule_count} rule(s) declared and found",
        flush=True,
    )
    stock = resolve_files(declaration, engine_root=found.root)

    started = time.time()
    design = SPACE.sample(np.random.default_rng(arguments.seed), arguments.budget)
    rows = run_points(
        design,
        found=found,
        work=arguments.work,
        stock=stock,
        model=declaration,
        workers=arguments.workers,
        timeout=arguments.timeout,
        tag="design",
    )
    repeats = run_points(
        np.tile(TRUTH, (len(SEED_REPEATS), 1)),
        found=found,
        work=arguments.work,
        stock=stock,
        model=declaration,
        workers=arguments.workers,
        timeout=arguments.timeout,
        tag="seedrep",
        seeds=np.array(SEED_REPEATS),
    )

    # The noise rule R1 and R2 used, applied unchanged: about four times the run-to-run spread
    # over simulation seeds at one point. It is measured here, not chosen.
    repeated = [row["channels"] for row in repeats if row["ok"]]
    if len(repeated) < 3:
        raise SystemExit(f"{len(repeated)} readable seed repeats; the noise rule needs the spread")
    measured_noise: dict[str, float] = {}
    print(f"\nseed spread over {len(repeated)} seeds, and the noise it declares:")
    for name in SHAPES:
        for moment in BIOPSIES:
            key = f"{name}_{int(moment)}"
            spread = float(np.std([row[key] for row in repeated], ddof=1))
            measured_noise[key] = 4.0 * spread
            print(f"  {key:<16} spread {spread:.5f}  ->  noise {4.0 * spread:.5f}")

    usable = [row for row in rows if row["ok"]]
    points = np.array([[row["rate"], row["adhesion"]] for row in usable], float)
    print(f"\n{len(usable)} of {len(rows)} design points readable")

    families = {
        "R2 channels only (count, radius, spacing)": list(CARRIED_NOISE),
        "the three shape channels only": list(measured_noise),
        "R2 channels and the shape channels": list(CARRIED_NOISE) + list(measured_noise),
    }
    every_noise = {**CARRIED_NOISE, **measured_noise}
    for title, channels in families.items():
        values = np.array([[row["channels"][key] for key in channels] for row in usable], float)
        if not np.all(np.isfinite(values)):
            print(f"\n=== {title}: a channel is not finite, skipped ===")
            continue
        screen = screen_channels(
            points,
            values,
            channels=tuple(channels),
            parameters=("rate", "adhesion"),
            noise={key: every_noise[key] for key in channels},
            prior_low=np.array([1.0e-3, 0.1]),
            prior_high=np.array([4.0e-3, 2.0]),
            log=(True, False),
        )
        print(f"\n=== {title} ===")
        print(screen.report())

    if arguments.out:
        arguments.out.parent.mkdir(parents=True, exist_ok=True)
        arguments.out.write_text(
            json.dumps(
                {
                    "model": arguments.model,
                    "design_seed": arguments.seed,
                    "truth": TRUTH.tolist(),
                    "declared_noise": {**CARRIED_NOISE, **measured_noise},
                    "design": rows,
                    "seed_repeats": repeats,
                },
                indent=2,
            )
        )
        print(f"\nwritten {arguments.out} in {(time.time() - started) / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
