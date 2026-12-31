"""What R1's and R2's channels could see, computed from their own records at zero engine calls.

This is the reading the protocol never took. R2 spent 400 engine calls adding the spacing channel
and R3 spent 400 more searching over the weights of all three, and both facts -- which channels see
a parameter and which do not -- were in R1's record from the day it finished. The screen is in
`agentic_labo.explore.identifiability`; this script only feeds it the committed JSON.

The channels are the ones the objective actually compares: the count in logarithm at a declared
noise of 0.1, the radius additively at 1.0 um, the spacing additively at 0.05 um, each at the four
registered biopsy times. The parameters are the two registered ones, rate in logarithm because its
prior is log-uniform.

Run: `uv run python experiments/2026-12-29_twin/screen.py`. It writes nothing and calls no engine.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from agentic_labo.explore import screen_channels  # noqa: E402

BIOPSIES = (180.0, 360.0, 540.0, 720.0)
NOISE = {
    **{f"log_count_{int(time)}": 0.1 for time in BIOPSIES},
    **{f"radius_{int(time)}": 1.0 for time in BIOPSIES},
    **{f"spacing_{int(time)}": 0.05 for time in BIOPSIES},
}
CHANNELS = tuple(NOISE)
PARAMETERS = ("rate", "adhesion")
LOG = (True, False)


def gather(record: dict) -> tuple[np.ndarray, np.ndarray]:
    """Every ok evaluation of every replicate and every method, as points and observations.

    Pooling the methods is deliberate: the screen is a property of the observation and the prior,
    not of a search, and a method that concentrated its points would otherwise be screened on a
    narrower design than the one the registration claimed.
    """
    points: list[list[float]] = []
    rows: list[list[float]] = []
    for replicate in record["replicates"]:
        for method in replicate["methods"].values():
            for evaluation in method["evaluations"]:
                if not evaluation.get("ok") or not evaluation.get("observation"):
                    continue
                seen = evaluation["observation"]
                if "spacings" not in seen:                 # R1 carried no spacing channel
                    continue
                points.append([evaluation["rate"], evaluation["adhesion"]])
                rows.append(
                    [float(np.log(value)) for value in seen["counts"]]
                    + [float(value) for value in seen["radii"]]
                    + [float(value) for value in seen["spacings"]]
                )
    return np.array(points, float), np.array(rows, float)


def gather_without_spacing(record: dict) -> tuple[np.ndarray, np.ndarray]:
    """R1's record, whose observation carried the count and the radius only."""
    points: list[list[float]] = []
    rows: list[list[float]] = []
    for replicate in record["replicates"]:
        for method in replicate["methods"].values():
            for evaluation in method["evaluations"]:
                if not evaluation.get("ok") or not evaluation.get("observation"):
                    continue
                seen = evaluation["observation"]
                points.append([evaluation["rate"], evaluation["adhesion"]])
                rows.append(
                    [float(np.log(value)) for value in seen["counts"]]
                    + [float(value) for value in seen["radii"]]
                )
    return np.array(points, float), np.array(rows, float)


def main() -> int:
    space_low = np.array([1.0e-3, 0.1])
    space_high = np.array([4.0e-3, 2.0])

    for name, path in (("R1", HERE / "results.json"), ("R2", HERE / "results_r2.json")):
        if not path.is_file():
            print(f"{name}: {path.name} absent, skipped")
            continue
        record = json.loads(path.read_text())
        points, observations = gather(record)
        if points.size:
            channels, noise = CHANNELS, NOISE
        else:
            points, observations = gather_without_spacing(record)
            channels = tuple(key for key in CHANNELS if not key.startswith("spacing"))
            noise = {key: NOISE[key] for key in channels}
        screen = screen_channels(
            points,
            observations,
            channels=channels,
            parameters=PARAMETERS,
            noise=noise,
            prior_low=space_low,
            prior_high=space_high,
            log=LOG,
        )
        print(f"\n=== {name}: {points.shape[0]} evaluated points, {len(channels)} channels ===")
        print(screen.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
