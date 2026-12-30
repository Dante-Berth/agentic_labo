"""Read `results.json` and print exactly the quantities [R1](../../PREREG.md) registered.

    uv run python experiments/2026-12-29_twin/analyse_twin.py

Nothing else is printed. A quantity that R1 does not list is exploratory, and printing it next to
the registered ones is how it becomes a result by accident.

The aggregation follows [L3](../../LAWS.md): one number per replicate first (the relative error of
that replicate's recovered parameter), then the mean and the sample standard deviation across
replicates, and never a pool of the evaluations inside a replicate.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def mean_sd(values) -> tuple[float, float]:
    """Mean and sample standard deviation (n − 1). With n = 1 the sd is undefined, not zero."""
    array = np.asarray(values, float)
    if array.size < 2:
        return float(array.mean()), float("nan")
    return float(array.mean()), float(array.std(ddof=1))


def verdict(search: tuple[float, float], control: tuple[float, float]) -> str:
    """R1's success line: below half the control's mean, with disjoint ±1 sd intervals."""
    (mean, sd), (control_mean, control_sd) = search, control
    if not np.isfinite(sd) or not np.isfinite(control_sd):
        return "not readable at n = 1"
    halved = mean < control_mean / 2
    disjoint = mean + sd < control_mean - control_sd
    if halved and disjoint:
        return "SUCCESS"
    if mean >= control_mean:
        return "KILL (no better than the prior)"
    return f"partial (halved={halved}, disjoint={disjoint})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results.json")
    arguments = parser.parse_args()
    written = json.loads(arguments.results.read_text())

    names = written["space"]["names"]
    truth = np.array(written["truth"]["point"], float)
    replicates = written["replicates"]
    methods = sorted({method for entry in replicates for method in entry["methods"]})

    print(f"{written['registered']} — truth {dict(zip(names, truth, strict=True))}, "
          f"budget {written['budget']} calls per method and replicate, "
          f"n = {len(replicates)} replicates")
    print(f"engine {written['engine']['branch']}@{written['engine']['commit'][:8]} "
          f"dirty={written['engine']['dirty']}")
    print(f"truth observation: counts {written['truth']['observation']['counts']}, "
          f"radii {[round(r, 2) for r in written['truth']['observation']['radii']]}")
    print()

    for method in methods:
        rows = [entry["methods"][method] for entry in replicates if method in entry["methods"]]
        if not rows:
            continue
        errors = np.array([row["relative_error"] for row in rows], float)
        control = np.array([row["control_relative_error"] for row in rows], float)
        calls = [row["calls"] for row in rows]
        print(f"## {method} ({len(rows)} replicates, {calls} calls)")
        for index, name in enumerate(names):
            search_stats = mean_sd(errors[:, index])
            control_stats = mean_sd(control[:, index])
            print(
                f"  {name:9s} relative error {search_stats[0]:.3f} +- {search_stats[1]:.3f}"
                f"   control {control_stats[0]:.3f} +- {control_stats[1]:.3f}"
                f"   -> {verdict(search_stats, control_stats)}"
            )
        discrepancies = mean_sd([row["best_score"] for row in rows])
        control_discrepancies = mean_sd([row["control_score"] for row in rows])
        print(
            f"  discrepancy at the best point {discrepancies[0]:.3f} +- {discrepancies[1]:.3f}"
            f"   control {control_discrepancies[0]:.3f} +- {control_discrepancies[1]:.3f}"
        )
        recovered = np.array([row["best_point"] for row in rows], float)
        for index, name in enumerate(names):
            found = mean_sd(recovered[:, index])
            print(
                f"  recovered {name:9s} {found[0]:.5g} +- {found[1]:.3g} "
                f"(truth {truth[index]:g})"
            )
        seconds = [
            evaluation["seconds"]
            for row in rows
            for evaluation in row.get("evaluations", [])
        ]
        if seconds:
            cost = mean_sd(seconds)
            print(f"  engine call {cost[0]:.1f} +- {cost[1]:.1f} s, "
                  f"{sum(seconds) / 3600:.2f} core-hours over {len(seconds)} calls")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
