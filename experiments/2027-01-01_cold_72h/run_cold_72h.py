"""R7: the T-cell channel of `models/tme-cold` at 72 simulated hours, untreated, five seeds per arm.

    uv run python experiments/2027-01-01_cold_72h/run_cold_72h.py --workers 6

Same arms, files, radii and gates as R6; the horizon is 4320 min and four frames are read (0, 24,
48 and 72 h) so the 72 h value is paired to the 24 h value of the same replicate. The settings
writer and the per-frame reads are R6's own functions, imported by path: a second copy would be a
second place for the reads to drift.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from agentic_labo.results import cell_frames, cell_type_names, read_cells  # noqa: E402
from agentic_labo.study import (  # noqa: E402
    confirm_gates,
    evaluate,
    open_experiment,
    seeds_for,
    write_record,
)

_R6 = REPO / "experiments" / "2026-12-31_cold_baseline" / "run_cold_baseline.py"
_spec = importlib.util.spec_from_file_location("r6_runner", _R6)
r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r6)

REGISTRATION = "R7"
MODEL = r6.MODEL
ARMS = r6.ARMS
REPLICATES = 5
HORIZON = 4320.0  # minutes: 72 simulated hours, the horizon R7 registered
HOURS = (0, 24, 48, 72)  # hourly saves, so the frame index is the hour
POINT_NAMES = r6.POINT_NAMES
DISTANCE = r6.DISTANCE


def read_run(run_directory: Path, settings_xml: Path) -> dict:
    """Four frames of `episode00000000`, read back with the arm named in the settings file."""
    text = settings_xml.read_text(encoding="utf-8")
    types = cell_type_names(text)
    frames = cell_frames(Path(run_directory) / "output" / "episode00000000")
    if len(frames) <= max(HOURS):
        raise RuntimeError(f"{len(frames)} cell frame(s) read; {max(HOURS) + 1} are needed")
    snaps = {f"h{h}": r6._snapshot(read_cells(frames[h], types=types)) for h in HOURS}
    found = [line for line in text.splitlines() if "cells_" in line and ".csv" in line]
    arm = next(
        (n for n in ARMS if any(f"cells_{n}.csv" in line for line in found)),
        None,
    )
    first = snaps["h0"]
    return {
        "arm": arm,
        "frames": len(frames),
        **snaps,
        "change": {k: snaps["h72"][k] - first[k] for k in first},
        "change_24_to_72": {k: snaps["h72"][k] - snaps["h24"][k] for k in first},
    }


_WHEN = ("h0", "h24", "h48", "h72", "change", "change_24_to_72")


def summarize(rows: list[dict]) -> dict:
    """Mean and sample sd over the seeds of one arm, per quantity and per time."""
    out: dict[str, dict] = {}
    for arm in ARMS:
        ok = [r for r in rows if r.get("arm") == arm and r.get("ok")]
        if not ok:
            out[arm] = {"seeds": 0}
            continue
        block: dict[str, object] = {"seeds": len(ok)}
        for when in _WHEN:
            block[when] = {
                key: {
                    "mean": float(np.nanmean([r["read"][when][key] for r in ok])),
                    "sd": float(np.nanstd([r["read"][when][key] for r in ok], ddof=1))
                    if len(ok) > 1
                    else float("nan"),
                }
                for key in sorted(ok[0]["read"][when])
            }
        out[arm] = block
    return out


def grade(summary: dict) -> dict:
    """R7's clauses, quoted from the registration.

    Success: every arm's mean nearest T-cell-to-tumor distance moves <= 10 um from 0 h to 72 h and
    every pair is separated at 72 h by more than 3 pooled seed sd. Kill: any move > 20 um, or any
    pair within 1 pooled sd. A move in (10, 20] um with no kill is inconclusive.
    """
    moves, ends, spreads = {}, {}, {}
    for arm in ARMS:
        block = summary.get(arm, {})
        if not block.get("change"):
            continue
        moves[arm] = abs(block["change"][DISTANCE]["mean"])
        ends[arm] = block["h72"][DISTANCE]["mean"]
        spreads[arm] = block["h72"][DISTANCE]["sd"]
    graded = len(moves) == len(ARMS)
    separations = {}
    for i, left in enumerate(ARMS):
        for right in ARMS[i + 1 :]:
            if left in ends and right in ends:
                pooled = float(np.sqrt((spreads[left] ** 2 + spreads[right] ** 2) / 2.0))
                gap = abs(ends[left] - ends[right])
                separations[f"{left}|{right}"] = {
                    "gap_um": gap,
                    "pooled_sd_um": pooled,
                    "gap_in_sd": None if pooled == 0 else gap / pooled,
                }
    success = (
        graded
        and all(m <= 10.0 for m in moves.values())
        and all(r6._separated(p, 3.0) for p in separations.values())
    )
    killed = graded and (
        any(m > 20.0 for m in moves.values())
        or any(not r6._separated(p, 1.0) for p in separations.values())
    )
    return {
        "graded": graded,
        "success": success,
        "killed": killed,
        "inconclusive": graded and not success and not killed,
        "t_cell_distance_change_um": moves,
        "t_cell_distance_at_72h_um": ends,
        "separations": separations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--work", type=Path, default=here / "work")
    parser.add_argument("--out", type=Path, default=here / "results_r7.json")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=7200.0)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--keep", action="store_true")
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
        [seeds_for(REGISTRATION, replicate=i, method="untreated")[0] for i in range(REPLICATES)]
    )
    points = np.array(
        [[a, HORIZON] for a in range(len(ARMS)) for _ in range(REPLICATES)], float
    )
    call_seeds = np.array(list(seeds) * len(ARMS))
    print(f"{len(points)} calls: {len(ARMS)} arms x {REPLICATES} seeds, 72 h each", flush=True)

    print("gates B and C on the first arm: two calls, one at a time", flush=True)
    confirmation = confirm_gates(
        study,
        np.array([0.0, HORIZON]),
        write_settings=r6.written_settings,
        seed=int(seeds[0]),
        substrate="drug_1",
        expect_dose=False,
    )
    if confirmation.repeat is not None:
        rep = confirmation.repeat
        print(f"  gate B: {rep.compared} compared, {len(rep.differing)} differing", flush=True)
    if confirmation.dose is not None:
        print(
            f"  gate C: drug_1 reached={confirmation.dose.reached} "
            f"peak={confirmation.dose.peak:.3g}",
            flush=True,
        )

    started = time.monotonic()
    evaluations = evaluate(
        study,
        points,
        tag="cold72",
        write_settings=r6.written_settings,
        read=read_run,
        workers=args.workers,
        timeout=args.timeout,
        seeds=call_seeds,
    )
    wall = time.monotonic() - started
    print(f"{len(evaluations)} calls in {wall:.0f} s", flush=True)

    rows = []
    for ev in evaluations:
        row = ev.as_dict(names=POINT_NAMES)
        value = ev.value if isinstance(ev.value, dict) else None
        row["arm"] = value["arm"] if value else ARMS[int(round(row["arm"]))]
        row["read"] = value
        rows.append(row)

    summary = summarize(rows)
    verdict = grade(summary)
    coupling = r6.size_coupling(
        [
            {**r, "read": {"change": r["read"]["change"]}} if r.get("read") else r
            for r in rows
        ]
    )
    for arm in ARMS:
        b = summary[arm]
        if not b.get("seeds"):
            print(f"{arm}: no readable call", flush=True)
            continue
        d = [b[h][DISTANCE]["mean"] for h in ("h0", "h24", "h48", "h72")]
        print(
            f"{arm}: T distance 0/24/48/72 h = " + " / ".join(f"{x:.2f}" for x in d)
            + f"  change {b['change'][DISTANCE]['mean']:+.2f} +- {b['change'][DISTANCE]['sd']:.2f}"
            + f"  tumor {b['h72']['tumor_count']['mean']:.0f}"
            + f"  rg {b['h72']['tumor_radius_of_gyration']['mean']:.2f}",
            flush=True,
        )
    for pair, p in verdict["separations"].items():
        print(f"{pair}: gap {p['gap_um']:.2f} um, pooled sd {p['pooled_sd_um']:.3f}", flush=True)
    print(
        f"success={verdict['success']} killed={verdict['killed']} "
        f"inconclusive={verdict['inconclusive']}",
        flush=True,
    )
    written = write_record(
        study,
        {
            "arms": list(ARMS),
            "replicates": REPLICATES,
            "horizon_minutes": HORIZON,
            "hours_read": list(HOURS),
            "contact_radius_t_cell_um": r6.T_CELL_RADIUS,
            "contact_radius_macrophage_um": r6.MACROPHAGE_RADIUS,
            "seeds": [int(s) for s in seeds],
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
