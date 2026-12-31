"""R6: the three cold phenotypes of `models/tme-cold`, untreated, five seeds each.

    uv run python experiments/2026-12-31_cold_baseline/run_cold_baseline.py --workers 6

What it does, in order: open R6 through `study.open_experiment`, which refuses a closed
registration, an unbuilt or dirty engine, an output file that exists, and a red gate D; put gates B
and C on the first arm with `study.confirm_gates`, which costs two calls and states that this arm is
untreated (`expect_dose=False`, so a control showing the drug is refused); then run fifteen calls —
three arms times five seeds — reading at 0 h and at 24 h exactly the quantities
[PREREG.md](../../PREREG.md) fixed for R6, and nothing else.

**Which arm is driven is written into the settings XML**, with `set_cells_file`. Every declared arm
travels to every run's `config/`, so the arm that ran is read from the settings file beside the
output and not inferred from the folder name.

**One call is four episodes and the four are bit-identical** on this checkout, so only
`episode00000000` is read. The other three are the same bytes; reading them would be reading one
replicate four times.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from agentic_labo.backend.settings import (  # noqa: E402
    enable_save,
    set_cells_file,
    set_max_time,
    set_save_interval,
    set_seed,
)
from agentic_labo.results import cell_frames, cell_type_names, read_cells  # noqa: E402
from agentic_labo.study import (  # noqa: E402
    confirm_gates,
    evaluate,
    open_experiment,
    seeds_for,
    write_record,
)
from agentic_labo.summaries.spatial import (  # noqa: E402
    contact_fraction,
    nearest_distances,
    radius_of_gyration,
)

REGISTRATION = "R6"
MODEL = "tme-cold"

# Fixed in R6 before any run. The contact radii come from a zero-call measurement on the three
# input files: at one voxel the T-cell score is 0.000 in all three arms, so that radius separates
# nothing and would stay at 0.000 for a population that moves 5.4 um in 24 h.
ARMS = ("desert", "excluded", "suppressed")
REPLICATES = 5
HORIZON = 1440.0          # minutes: 24 simulated hours, the horizon R6 registered
INTERVAL = 60.0           # one full save an hour, so 0 h and 24 h are both saved
T_CELL_RADIUS = 5.0       # um
MACROPHAGE_RADIUS = 10.0  # um
TUMOR, T_CELL, MACROPHAGE = "tumor", "t_cell", "macrophage"

# A point carries the arm and the horizon, and the column names say which is which.
POINT_NAMES = ("arm", "horizon_minutes")


def written_settings(
    stock_xml: Path, destination: Path, point: np.ndarray, seed: int | None
) -> Path:
    """The stock settings with the arm, the seed and the horizon written in. SVG off.

    `stock_xml` lives in `models/tme-cold/files` and is read, never written: gate D digested those
    bytes, and a study that edited them in place would make the gate certify a file that no longer
    exists.
    """
    arm = ARMS[int(round(float(np.asarray(point).ravel()[0])))]
    horizon = float(np.asarray(point).ravel()[1])
    text = stock_xml.read_text(encoding="utf-8")
    text = set_cells_file(text, f"cells_{arm}.csv")
    if seed is not None:
        text = set_seed(text, seed)
    text = set_max_time(text, horizon)
    text = set_save_interval(text, INTERVAL, section="full_data")
    text = enable_save(text, False, section="SVG")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination


def _groups(frame) -> dict[str, np.ndarray]:
    """`(n, 2)` positions per type. A type with no cell left gives an empty array, not a hole."""
    x, y = frame.x, frame.y
    out = {}
    for name in (TUMOR, T_CELL, MACROPHAGE):
        mask = frame.of_type(name)
        out[name] = np.column_stack([x[mask], y[mask]]) if mask.any() else np.empty((0, 2))
    return out


def _snapshot(frame) -> dict[str, float]:
    """Every quantity R6 registered, from one frame. `nan` where a population is empty."""
    groups = _groups(frame)
    tumor = groups[TUMOR]
    reads: dict[str, float] = {
        "tumor_count": float(len(tumor)),
        "t_cell_count": float(len(groups[T_CELL])),
        "macrophage_count": float(len(groups[MACROPHAGE])),
        "tumor_radius_of_gyration": radius_of_gyration(tumor) if len(tumor) else float("nan"),
        "t_cell_contact": contact_fraction(tumor, groups[T_CELL], T_CELL_RADIUS),
        "macrophage_contact": contact_fraction(tumor, groups[MACROPHAGE], MACROPHAGE_RADIUS),
    }
    for name, short in ((T_CELL, "t_cell"), (MACROPHAGE, "macrophage")):
        probe = groups[name]
        if len(tumor) == 0 or len(probe) == 0:
            reads[f"{short}_nearest_mean"] = float("nan")
            reads[f"{short}_nearest_min"] = float("nan")
            continue
        distances = nearest_distances(tumor, probe)
        reads[f"{short}_nearest_mean"] = float(distances.mean())
        reads[f"{short}_nearest_min"] = float(distances.min())
    return reads


def read_run(run_directory: Path, settings_xml: Path) -> dict:
    """The first and the last save of `episode00000000`, and the change between them.

    Reads the arm back out of the settings file that drove the call, so the record states which
    initial condition produced these numbers rather than trusting the run's name for it.
    """
    text = settings_xml.read_text(encoding="utf-8")
    types = cell_type_names(text)
    episode = Path(run_directory) / "output" / "episode00000000"
    frames = cell_frames(episode)
    if len(frames) < 2:
        raise RuntimeError(f"{episode} holds {len(frames)} cell frame(s); 0 h and 24 h are needed")

    start = _snapshot(read_cells(frames[0], types=types))
    end = _snapshot(read_cells(frames[-1], types=types))
    found = [line for line in text.splitlines() if "cells_" in line and ".csv" in line]
    arm = next(
        (name for name in ARMS if any(f"cells_{name}.csv" in line for line in found)),
        None,
    )
    return {
        "arm": arm,
        "frames": len(frames),
        "start": start,
        "end": end,
        "change": {key: end[key] - start[key] for key in start},
    }


def summarize(rows: list[dict]) -> dict:
    """Mean and standard deviation over the seeds of one arm, per arm and per quantity.

    The spread over seeds is what R6's clauses are stated against, so it is computed here and not
    left to a reader: a clause graded by eye against a column of five numbers is not a clause.
    """
    out: dict[str, dict] = {}
    for arm in ARMS:
        values = [row for row in rows if row.get("arm") == arm and row.get("ok")]
        if not values:
            out[arm] = {"seeds": 0}
            continue
        block: dict[str, object] = {"seeds": len(values)}
        for when in ("start", "end", "change"):
            keys = sorted(values[0]["read"][when])
            block[when] = {
                key: {
                    "mean": float(np.nanmean([row["read"][when][key] for row in values])),
                    "sd": float(np.nanstd([row["read"][when][key] for row in values], ddof=1))
                    if len(values) > 1
                    else float("nan"),
                }
                for key in keys
            }
        out[arm] = block
    return out


DISTANCE = "t_cell_nearest_mean"


def _separated(pair: dict, factor: float) -> bool:
    """True when the gap exceeds `factor` pooled standard deviations, or the spread is exactly 0."""
    if pair["gap_in_sd"] is None:
        return pair["gap_um"] > 0.0
    return pair["gap_in_sd"] > factor


def grade(summary: dict) -> dict:
    """R6's amended clauses, applied to the summary. Quoted from the registration.

    Success: every arm moves its mean nearest T-cell-to-tumor distance by at most 10 um, and the
    three arms' 24-hour values stay separated by more than three pooled seed standard deviations.
    Kill: any arm moves that distance by more than 20 um, or any two arms come within one pooled sd.

    The contact fractions carry **no clause**, by the amendment of 2026-12-31: at 5 um the score is
    a knife edge on a hexagonal lattice -- measured, the pilot moved it by 0.121 while the cells
    moved 0.002 um -- so a threshold on it would grade lattice jitter.
    """
    moves, ends, spreads = {}, {}, {}
    for arm in ARMS:
        block = summary.get(arm, {})
        if not block.get("change"):
            continue
        moves[arm] = abs(block["change"][DISTANCE]["mean"])
        ends[arm] = block["end"][DISTANCE]["mean"]
        spreads[arm] = block["end"][DISTANCE]["sd"]

    graded = len(moves) == len(ARMS)
    separations = {}
    for first in range(len(ARMS)):
        for second in range(first + 1, len(ARMS)):
            left, right = ARMS[first], ARMS[second]
            if left not in ends or right not in ends:
                continue
            pooled = float(np.sqrt((spreads[left] ** 2 + spreads[right] ** 2) / 2.0))
            gap = abs(ends[left] - ends[right])
            separations[f"{left}|{right}"] = {
                "gap_um": gap,
                "pooled_sd_um": pooled,
                # None, not infinity: a JSON file with `Infinity` in it is not JSON. A zero
                # spread means five seeds gave one value, and the reading has to say so.
                "gap_in_sd": None if pooled == 0 else gap / pooled,
            }

    success = (
        graded
        and all(move <= 10.0 for move in moves.values())
        and all(_separated(pair, 3.0) for pair in separations.values())
    )
    killed = graded and (
        any(move > 20.0 for move in moves.values())
        or any(not _separated(pair, 1.0) for pair in separations.values())
    )
    return {
        "graded": graded,
        "success": success,
        "killed": killed,
        "t_cell_distance_change_um": moves,
        "t_cell_distance_at_24h_um": ends,
        "separations": separations,
    }


def size_coupling(rows: list[dict]) -> dict:
    """Per arm, the contact change against the tumor-count change, seed by seed.

    The regression IDEAS.md demands before any reward is written, run here at zero extra engine
    cost. Five seeds is five points: the correlation is reported with its n and is not a test.
    """
    out = {}
    for arm in ARMS:
        changes = [row["read"]["change"] for row in rows if row.get("arm") == arm and row.get("ok")]
        if len(changes) < 2:
            out[arm] = {"n": len(changes)}
            continue
        size = np.array([change["tumor_count"] for change in changes], float)
        contact = np.array([change["t_cell_contact"] for change in changes], float)
        constant = size.std() == 0 or contact.std() == 0
        out[arm] = {
            "n": len(changes),
            "tumor_count_change": size.tolist(),
            "t_cell_contact_change": contact.tolist(),
            "correlation": None if constant else float(np.corrcoef(size, contact)[0, 1]),
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=Path(__file__).resolve().parent / "work")
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "results_r6.json"
    )
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=3600.0)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--keep", action="store_true", help="keep the cell frames of every run")
    parser.add_argument(
        "--horizon",
        type=float,
        default=HORIZON,
        help=f"minutes per episode. R6 registered {HORIZON:.0f}; another value is a pilot, is "
        "printed as such and is stamped into the record.",
    )
    parser.add_argument(
        "--no-gates",
        action="store_true",
        help="skip gates B and C. The record then says so, and the reading has to say why.",
    )
    args = parser.parse_args()

    study = open_experiment(
        REGISTRATION,
        model=MODEL,
        work=args.work,
        out=args.out,
        allow_dirty=args.allow_dirty,
        overwrite=args.overwrite,
        keep=args.keep,
    )

    seeds = np.array(
        [
            seeds_for(REGISTRATION, replicate=index, method="untreated")[0]
            for index in range(REPLICATES)
        ]
    )
    if args.horizon != HORIZON:
        print(
            f"PILOT: {args.horizon:.0f} min per episode, not the {HORIZON:.0f} R6 registered. "
            "This record does not grade R6.",
            flush=True,
        )
    points = np.array(
        [[index, args.horizon] for index in range(len(ARMS)) for _ in range(REPLICATES)], float
    )
    call_seeds = np.array(list(seeds) * len(ARMS))
    print(
        f"{len(points)} calls: {len(ARMS)} arms x {REPLICATES} seeds, "
        f"{args.horizon / 60:.0f} h each",
        flush=True,
    )

    confirmation = None
    if not args.no_gates:
        print("gates B and C on the first arm: two calls, one at a time", flush=True)
        confirmation = confirm_gates(
            study,
            np.array([0.0, args.horizon]),
            write_settings=written_settings,
            seed=int(seeds[0]),
            substrate="drug_1",
            expect_dose=False,
        )
        repeat, dose = confirmation.repeat, confirmation.dose
        if repeat is not None:
            print(
                f"  gate B: {repeat.compared} file(s) compared, {len(repeat.differing)} differing",
                flush=True,
            )
        if dose is not None:
            print(f"  gate C: drug_1 reached={dose.reached} peak={dose.peak:.3g}", flush=True)

    started = time.monotonic()
    evaluations = evaluate(
        study,
        points,
        tag="cold",
        write_settings=written_settings,
        read=read_run,
        workers=args.workers,
        timeout=args.timeout,
        seeds=call_seeds,
    )
    print(f"{len(evaluations)} calls in {time.monotonic() - started:.0f} s", flush=True)

    rows = []
    for evaluation in evaluations:
        row = evaluation.as_dict(names=POINT_NAMES)
        value = evaluation.value if isinstance(evaluation.value, dict) else None
        row["arm"] = value["arm"] if value else ARMS[int(round(row["arm"]))]
        row["read"] = value
        rows.append(row)

    summary = summarize(rows)
    verdict = grade(summary)
    coupling = size_coupling(rows)
    for arm in ARMS:
        block = summary[arm]
        if not block.get("seeds"):
            print(f"{arm}: no readable call", flush=True)
            continue
        end, change = block["end"], block["change"]
        print(
            f"{arm}: tumor {end['tumor_count']['mean']:.1f} +- {end['tumor_count']['sd']:.1f}  "
            f"t_cell contact {end['t_cell_contact']['mean']:.3f} "
            f"(change {change['t_cell_contact']['mean']:+.3f})  "
            f"mac contact {end['macrophage_contact']['mean']:.3f} "
            f"(change {change['macrophage_contact']['mean']:+.3f})  "
            f"t_cell distance change {change['t_cell_nearest_mean']['mean']:+.2f} um",
            flush=True,
        )
    for pair, block in verdict["separations"].items():
        print(
            f"{pair}: gap {block['gap_um']:.2f} um, pooled sd {block['pooled_sd_um']:.3f} um"
            + ("" if block["gap_in_sd"] is None else f" = {block['gap_in_sd']:.1f} sd"),
            flush=True,
        )
    print(f"success={verdict['success']} killed={verdict['killed']}", flush=True)

    written = write_record(
        study,
        {
            "arms": list(ARMS),
            "replicates": REPLICATES,
            "horizon_minutes": args.horizon,
            "registered_horizon_minutes": HORIZON,
            "save_interval_minutes": INTERVAL,
            "contact_radius_t_cell_um": T_CELL_RADIUS,
            "contact_radius_macrophage_um": MACROPHAGE_RADIUS,
            "seeds": [int(seed) for seed in seeds],
            "episodes_read_per_call": 1,
            "runs": rows,
            "summary": summary,
            "verdict": verdict,
            "size_coupling": coupling,
        },
        confirmation=confirmation,
    )
    print(f"wrote {written}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
