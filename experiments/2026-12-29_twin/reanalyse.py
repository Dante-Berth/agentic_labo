"""Re-analyse R1 and R2 against the three baselines their registrations never named. Zero calls.

This is a **correction**, not a new study. It reads the committed records and recomputes three
quantities that were available before any of the three studies were registered, and that change
what two of them concluded:

1. **The paired difference.** The design pairs the selected point against the control on the same
   noise seed, the same search seed and the same engine calls — `control_point` *is* the first
   proposal of that very run. [LAWS.md](../../LAWS.md) L3 then requires the mean and spread of the
   per-replicate *differences*. R1's verdict was read off two unpaired means instead, and the
   paired statistic has a different sign on one method and no magnitude on either.

2. **The oracle inside the evaluated set.** The lowest parameter error among the points the search
   already paid for. It separates two failures a single argmin error confounds: the search never
   proposed a good point, and the discrepancy ranked a good point below a bad one. Nothing here
   costs an engine call — the points are in the record.

3. **The prior centre.** A constant estimator that spends no engine time at all. A method that does
   not beat it has not been shown to use the data. No registration named this baseline, and
   [PREREG.md](../../PREREG.md) registered the first random proposal instead, which is weaker.

    uv run python experiments/2026-12-29_twin/reanalyse.py

Every number it prints is a function of the committed JSON alone, so re-running it is the check.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

STUDIES = {"R1": "results.json", "R2": "results_r2.json"}
PARAMETERS = ("rate", "adhesion")


def relative(point: dict[str, float], truth: dict[str, float]) -> dict[str, float]:
    return {name: abs(point[name] - truth[name]) / abs(truth[name]) for name in PARAMETERS}


def prior_centre(space: dict) -> dict[str, float]:
    """The middle of the prior, in the prior's own geometry.

    A log-uniform parameter's centre is the geometric mean: the arithmetic mean of a log prior is
    not its median and would make the baseline look worse than the prior actually is.
    """
    centre = {}
    for index, name in enumerate(space["names"]):
        low, high = space["low"][index], space["high"][index]
        centre[name] = float(np.sqrt(low * high)) if name == "rate" else float((low + high) / 2)
    return centre


def paired(values: list[float]) -> dict[str, float]:
    """Mean, spread and standard error of a paired difference, at the five replicates we have."""
    array = np.asarray(values, float)
    sd = float(array.std(ddof=1))
    return {
        "per_replicate": [round(float(value), 4) for value in array],
        "mean": float(array.mean()),
        "sd": sd,
        "se": sd / np.sqrt(array.size),
        "standard_errors_from_zero": abs(float(array.mean())) / (sd / np.sqrt(array.size))
        if sd > 0
        else float("inf"),
    }


def analyse(record: dict) -> dict:
    names = record["space"]["names"]
    truth = dict(zip(names, record["truth"]["point"], strict=True))
    centre = prior_centre(record["space"])
    centre_error = relative(centre, truth)
    out: dict = {
        "registered": record["registered"],
        "truth": truth,
        "prior_centre": centre,
        "prior_centre_relative_error": centre_error,
        "methods": {},
    }
    for method in record["replicates"][0]["methods"]:
        differences = {name: [] for name in PARAMETERS}
        selected = {name: [] for name in PARAMETERS}
        oracle = {name: [] for name in PARAMETERS}
        control_index = []
        for replicate in record["replicates"]:
            result = replicate["methods"][method]
            best = dict(zip(names, result["best_point"], strict=True))
            control = dict(zip(names, result["control_point"], strict=True))
            best_error = relative(best, truth)
            control_error = relative(control, truth)
            for name in PARAMETERS:
                differences[name].append(best_error[name] - control_error[name])
                selected[name].append(best_error[name])
            readable = [
                evaluation for evaluation in result["evaluations"] if evaluation.get("ok")
            ]
            for name in PARAMETERS:
                oracle[name].append(
                    min(relative(evaluation, truth)[name] for evaluation in readable)
                )
            # Where in the budget the selected point sits. A control that is also the selected
            # point makes its own paired difference zero by construction, and that happened.
            best_name = min(readable, key=lambda e: (e["score"] is None, e["score"]))["name"]
            control_index.append(int(best_name.rsplit("_", 1)[1]))
        out["methods"][method] = {
            "selected_relative_error": {
                name: float(np.mean(selected[name])) for name in PARAMETERS
            },
            "oracle_in_evaluated_set": {
                name: float(np.mean(oracle[name])) for name in PARAMETERS
            },
            "paired_selected_minus_control": {
                name: paired(differences[name]) for name in PARAMETERS
            },
            "selected_point_index_in_budget": control_index,
            "beats_prior_centre": {
                name: bool(np.mean(selected[name]) < centre_error[name]) for name in PARAMETERS
            },
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "results_reanalysis.json")
    arguments = parser.parse_args()

    analyses = {}
    for study, filename in STUDIES.items():
        path = HERE / filename
        if not path.is_file():
            print(f"{path} is missing", file=sys.stderr)
            return 1
        analyses[study] = analyse(json.loads(path.read_text()))

    for study, analysis in analyses.items():
        centre = analysis["prior_centre_relative_error"]
        print(f"\n=== {study} (registered {analysis['registered']}) ===")
        written = ", ".join(f"{name} {centre[name]:.3f}" for name in PARAMETERS)
        print(f"  prior centre, zero engine calls: {written}")
        for method, numbers in analysis["methods"].items():
            selected = numbers["selected_relative_error"]
            oracle = numbers["oracle_in_evaluated_set"]
            print(f"  {method}")
            for name in PARAMETERS:
                pair = numbers["paired_selected_minus_control"][name]
                print(
                    f"    {name:9s} selected {selected[name]:.3f} | oracle in set "
                    f"{oracle[name]:.3f} | paired {pair['mean']:+.3f} +- {pair['sd']:.3f} "
                    f"(se {pair['se']:.3f}, {pair['standard_errors_from_zero']:.2f} se from 0)"
                )
            where = numbers["selected_point_index_in_budget"]
            print(f"    selected at index {where} of the budget")

    arguments.out.write_text(
        json.dumps(
            {
                "what": "paired re-analysis of R1 and R2 plus two unregistered baselines",
                "engine_calls": 0,
                "source": {study: filename for study, filename in STUDIES.items()},
                "studies": analyses,
            },
            indent=2,
        )
    )
    print(f"\nwritten {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
