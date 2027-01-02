"""R9: does the kill path of `models/tme-hot` fire, and does the layout still decide the outcome?

    uv run python experiments/2027-01-02_hot_kill_path/run_hot_kill_path.py --workers 6

Three arms x two conditions (attack on, attack off) x five seeds, 24 simulated hours, hourly
frames. The attack is switched off by writing `attack_rate` = 0 for the tumor target in the run's
own copy of the settings, the way the arm and the seed are written: the model files and their gate D
digests are untouched. The per-frame reads are R6's own functions, imported by path.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from agentic_labo.backend.settings import (  # noqa: E402
    cell_definition_of,
    enable_save,
    set_cell_parameter,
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

_R6 = REPO / "experiments" / "2026-12-31_cold_baseline" / "run_cold_baseline.py"
_spec = importlib.util.spec_from_file_location("r6_runner", _R6)
r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r6)

REGISTRATION = "R9"
MODEL = "tme-hot"
ARMS = r6.ARMS
CONDITIONS = ("on", "off")
REPLICATES = 5
HORIZON = 1440.0  # minutes: 24 simulated hours
HOURS = tuple(range(25))  # hourly saves, so the frame index is the hour
POINT_NAMES = ("arm", "horizon_minutes", "attack_on")
COUNT = "tumor_count"
DISTANCE = r6.DISTANCE
# R9's clauses, quoted from the registration
KILL_PATH_MEAN = -20.0  # success: mean paired difference at most this, in every arm
KILL_PATH_DEAD = -5.0  # kill: any arm above this is a fault of the kill path
LAYOUT_SUCCESS_SD = 2.0
LAYOUT_KILL_SD = 1.0


def written_settings(
    stock_xml: Path, destination: Path, point: np.ndarray, seed: int | None
) -> Path:
    """The model's settings with the arm, the seed, the horizon and the attack switch written in."""
    values = np.asarray(point, float).ravel()
    arm = ARMS[int(round(values[0]))]
    text = stock_xml.read_text(encoding="utf-8")
    text = set_cells_file(text, f"cells_{arm}.csv")
    if seed is not None:
        text = set_seed(text, seed)
    text = set_max_time(text, float(values[1]))
    text = set_save_interval(text, r6.INTERVAL, section="full_data")
    text = enable_save(text, False, section="SVG")
    if int(round(values[2])) == 0:
        start, end = cell_definition_of(text, "t_cell")
        targets = re.findall(r'<attack_rate name="([^"]+)"', text[start:end])
        text = set_cell_parameter(
            text,
            cell_type="t_cell",
            element="attack_rate",
            value=0.0,
            occurrence=targets.index("tumor"),
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination


def read_run(run_directory: Path, settings_xml: Path) -> dict:
    """Every hourly frame of `episode00000000`, and the attack switch read back from the file."""
    text = settings_xml.read_text(encoding="utf-8")
    types = cell_type_names(text)
    frames = cell_frames(Path(run_directory) / "output" / "episode00000000")
    if len(frames) <= max(HOURS):
        raise RuntimeError(f"{len(frames)} cell frame(s) read; {max(HOURS) + 1} are needed")
    start, end = cell_definition_of(text, "t_cell")
    targets = re.findall(r'<attack_rate name="([^"]+)"[^>]*>([^<]*)<', text[start:end])
    rate = float(dict(targets)["tumor"])
    arm = next((n for n in ARMS if f"cells_{n}.csv" in text), None)
    series = [r6._snapshot(read_cells(frames[h], types=types)) for h in HOURS]
    return {
        "arm": arm,
        "attack_on": rate > 0.0,
        "attack_rate_read_back": rate,
        "series": {k: [s[k] for s in series] for k in series[0]},
        "final": series[-1],
    }


def _sd(values: list[float]) -> float:
    return float(np.std(values, ddof=1)) if len(values) > 1 else float("nan")


def paired_effects(rows: list[dict]) -> dict:
    """Per arm: the seed-paired difference of the 24 h tumor count, attack on minus off.

    One number per seed first (the replicate unit), then mean and sample sd across seeds. Rows are
    matched on the seed, never on the order they came back in.
    """
    out: dict[str, dict] = {}
    for arm in ARMS:
        on = {r["seed"]: r["read"]["final"][COUNT] for r in rows if _is(r, arm, True)}
        off = {r["seed"]: r["read"]["final"][COUNT] for r in rows if _is(r, arm, False)}
        seeds = sorted(set(on) & set(off))
        diffs = [on[s] - off[s] for s in seeds]
        out[arm] = {
            "seeds": len(seeds),
            "differences": diffs,
            "mean": float(np.mean(diffs)) if diffs else float("nan"),
            "sd": _sd(diffs),
            "all_negative": bool(diffs) and all(d < 0 for d in diffs),
            "count_on": {"mean": _mean(on.values()), "sd": _sd(list(on.values()))},
            "count_off": {"mean": _mean(off.values()), "sd": _sd(list(off.values()))},
        }
    return out


def _mean(values) -> float:
    values = list(values)
    return float(np.mean(values)) if values else float("nan")


def _is(row: dict, arm: str, attack_on: bool) -> bool:
    read = row.get("read")
    return bool(row.get("ok") and read and read["arm"] == arm and read["attack_on"] == attack_on)


def layout_contrast(rows: list[dict]) -> dict:
    """desert minus suppressed, attack on, paired on the seed, in pooled seed sd of the counts."""
    on = {
        arm: {r["seed"]: r["read"]["final"][COUNT] for r in rows if _is(r, arm, True)}
        for arm in ("desert", "suppressed")
    }
    seeds = sorted(set(on["desert"]) & set(on["suppressed"]))
    diffs = [on["desert"][s] - on["suppressed"][s] for s in seeds]
    sd_d = _sd(list(on["desert"].values()))
    sd_s = _sd(list(on["suppressed"].values()))
    pooled = float(np.sqrt((sd_d**2 + sd_s**2) / 2.0))
    mean = float(np.mean(diffs)) if diffs else float("nan")
    return {
        "seeds": len(seeds),
        "mean_difference": mean,
        "pooled_sd": pooled,
        "difference_in_sd": None if not pooled else mean / pooled,
    }


def grade(effects: dict, contrast: dict) -> dict:
    """R9's clauses. Claim 1 (kill path) and claim 2 (layout) are graded separately."""
    graded = (
        all(effects[a]["seeds"] == REPLICATES for a in ARMS) and contrast["seeds"] == REPLICATES
    )
    means = {a: effects[a]["mean"] for a in ARMS}
    kill_success = graded and all(
        effects[a]["mean"] <= KILL_PATH_MEAN and effects[a]["all_negative"] for a in ARMS
    )
    kill_fault = graded and any(effects[a]["mean"] > KILL_PATH_DEAD for a in ARMS)
    ratio = contrast["difference_in_sd"]
    layout_success = graded and ratio is not None and ratio > LAYOUT_SUCCESS_SD
    layout_killed = graded and (
        ratio is None or ratio <= LAYOUT_KILL_SD or contrast["mean_difference"] <= 0
    )
    return {
        "graded": graded,
        "kill_path": {
            "success": kill_success,
            "fault": kill_fault,
            "inconclusive": graded and not kill_success and not kill_fault,
            "mean_paired_difference": means,
        },
        "layout": {
            "success": layout_success,
            "killed": layout_killed,
            "inconclusive": graded and not layout_success and not layout_killed,
            **contrast,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--work", type=Path, default=here / "work")
    parser.add_argument("--out", type=Path, default=here / "results_r9.json")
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
    cells = [(a, on) for a in range(len(ARMS)) for on in (1, 0)]
    points = np.array([[a, HORIZON, on] for a, on in cells for _ in range(REPLICATES)], float)
    call_seeds = np.array(list(seeds) * len(cells))
    print(f"{len(points)} calls: {len(ARMS)} arms x 2 conditions x {REPLICATES} seeds", flush=True)

    print("gate B on desert, attack on: two calls, one at a time (no gate C: no field)", flush=True)
    confirmation = confirm_gates(
        study,
        np.array([0.0, HORIZON, 1.0]),
        write_settings=written_settings,
        seed=int(seeds[0]),
    )
    if confirmation.repeat is not None:
        rep = confirmation.repeat
        print(f"  gate B: {rep.compared} compared, {len(rep.differing)} differing", flush=True)

    started = time.monotonic()
    evaluations = evaluate(
        study,
        points,
        tag="hotkill",
        write_settings=written_settings,
        read=read_run,
        workers=args.workers,
        timeout=args.timeout,
        seeds=call_seeds,
    )
    wall = time.monotonic() - started
    print(f"{len(evaluations)} calls in {wall:.0f} s", flush=True)

    rows = []
    for ev, seed in zip(evaluations, call_seeds, strict=True):
        row = ev.as_dict(names=POINT_NAMES)
        row["seed"] = int(seed)
        row["read"] = ev.value if isinstance(ev.value, dict) else None
        rows.append(row)

    effects = paired_effects(rows)
    contrast = layout_contrast(rows)
    verdict = grade(effects, contrast)
    for arm in ARMS:
        e = effects[arm]
        print(
            f"{arm}: tumor at 24 h on {e['count_on']['mean']:.1f} +- {e['count_on']['sd']:.1f}, "
            f"off {e['count_off']['mean']:.1f} +- {e['count_off']['sd']:.1f}, paired on-off "
            f"{e['mean']:+.1f} +- {e['sd']:.1f} (n={e['seeds']})",
            flush=True,
        )
    print(f"layout desert-suppressed (on): {contrast}", flush=True)
    print(f"verdict: {verdict}", flush=True)
    written = write_record(
        study,
        {
            "arms": list(ARMS),
            "conditions": list(CONDITIONS),
            "replicates": REPLICATES,
            "horizon_minutes": HORIZON,
            "seeds": [int(s) for s in seeds],
            "episodes_read_per_call": 1,
            "runs": rows,
            "paired_effects": effects,
            "layout_contrast": contrast,
            "verdict": verdict,
        },
        confirmation=confirmation,
    )
    print(f"wrote {written}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
