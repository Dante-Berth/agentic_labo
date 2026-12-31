"""R4's registered readings, every one of them, from R4's committed record at zero engine calls.

R4 registered four things to read, and this script reads all four so that none is read only when
it is favourable:

1. the mean relative error of each method against the two thresholds fixed beforehand (0.550 on
   the rate, 0.813 on the adhesion);
2. the paired difference against the **prior-draw** control, per replicate;
3. the same against the **prior-centre constant**, which spends no engine call and whose error
   R4 registered as [0.618, 1.625] before this code existed;
4. the channel screen re-run on R4's own evaluated points, which the registration requires whatever
   the ranking says, because a method cannot be judged on a parameter the measurement cannot see.

The statistic is `domain.paired.paired_difference`, not a hand-rolled mean. An earlier audit script
in this folder recomputed the same quantity by hand one day after that module was written, which is
how an unpaired verdict survived into a closed registration.

Run: `uv run python experiments/2026-12-29_twin/analyse_r4.py`. It writes nothing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

from screen import CHANNELS, LOG, NOISE, PARAMETERS, gather  # noqa: E402

from agentic_labo.domain import paired_difference  # noqa: E402
from agentic_labo.explore import screen_channels  # noqa: E402

# Registered in PREREG.md R4 before the run, and not revisable after it.
THRESHOLD = {"rate": 0.550, "adhesion": 0.813}


def errors(record: dict, method: str, *, key: str) -> np.ndarray:
    """One relative error per replicate, in the space's column order."""
    return np.array(
        [replicate["methods"][method][key] for replicate in record["replicates"]], float
    )


def main() -> int:
    path = HERE / "results_r4.json"
    record = json.loads(path.read_text())
    names = record["space"]["names"]
    truth = np.array(record["truth"]["point"], float)
    methods = list(record["replicates"][0]["methods"])
    constant = np.array(record["prior_centre_control"]["relative_error"], float)

    print(f"R4: truth {truth}, {len(record['replicates'])} replicates, budget {record['budget']}")
    print(f"the prior-centre constant, at zero engine calls: {np.round(constant, 3)}")
    print(f"registered thresholds: {THRESHOLD}\n")

    for index, name in enumerate(names):
        print(f"--- {name} (threshold {THRESHOLD[name]}) ---")
        for method in methods:
            found = errors(record, method, key="relative_error")[:, index]
            control = errors(record, method, key="control_relative_error")[:, index]
            against_draw = paired_difference(found, control, seeds=len(found))
            against_constant = paired_difference(
                found, np.full(found.shape, constant[index]), seeds=len(found)
            )
            verdict = "meets" if found.mean() < THRESHOLD[name] else "MISSES"
            print(
                f"  {method:<10} {found.mean():.3f} +- {found.std(ddof=1):.3f}  "
                f"({verdict} the threshold)"
            )
            print(
                f"    vs prior draw      {against_draw.mean:+.3f} +- {against_draw.sd:.3f}  "
                f"se {against_draw.se:.3f}  t {against_draw.t:+.2f}"
            )
            print(
                f"    vs prior centre    {against_constant.mean:+.3f} +- "
                f"{against_constant.sd:.3f}  se {against_constant.se:.3f}  "
                f"t {against_constant.t:+.2f}"
            )
        both = {
            method: errors(record, method, key="relative_error")[:, index] for method in methods
        }
        if len(methods) == 2:
            first, second = methods
            between = paired_difference(both[first], both[second], seeds=len(both[first]))
            print(
                f"  {first} - {second}: {between.mean:+.3f} +- {between.sd:.3f}  "
                f"se {between.se:.3f}  t {between.t:+.2f}"
            )
        print()

    # --- the screen on R4's own points, which R4 registered as a required read -----------------
    points, observations = gather(record)
    screen = screen_channels(
        points,
        observations,
        channels=CHANNELS,
        parameters=PARAMETERS,
        noise=NOISE,
        prior_low=np.array(record["space"]["low"], float),
        prior_high=np.array(record["space"]["high"], float),
        log=LOG,
    )
    print(f"=== the screen on R4's own {points.shape[0]} evaluated points ===")
    print(screen.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
