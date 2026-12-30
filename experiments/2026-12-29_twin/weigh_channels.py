"""R3 arm A — the five registered channel weightings, re-scored on R2's record. Zero engine calls.

`RandomSearch.ask` draws from the prior with its own generator and never reads a score, so the 40
points a replicate evaluated are fixed by its search seed, whatever weighting scored them.
Re-scoring those recorded points under a new weighting and re-taking the argmin is therefore **not
an approximation of** the random search at that weighting — it is that search, exactly. Every
evaluation in `results_r2.json` stores its clean simulated observation and every replicate stores
its noisy pseudo-biopsy, so this whole arm reads one file and spends no engine time.

What this arm is for, and what it is not. It **selects** the one weighting arm B carries to the
engine, by the rule registered in PREREG.md before any of it was run: the lowest rate error mean
among the weightings whose adhesion error mean is at or below W1's, ties broken toward the smaller
spacing weight. Its own numbers are a selection, not a result. Only arm B, on new engine calls at a
criterion fixed in advance, can answer R3.

Its gate: at W1 the re-scoring must reproduce R2's random-search result for all 5 replicates — the
same selected point and the same error, exactly. A re-scoring that cannot reproduce the run it
re-scores is measuring its own bug.

    uv run python experiments/2026-12-29_twin/weigh_channels.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from twin import Observation, score  # noqa: E402

from agentic_labo.explore.space import relative_error  # noqa: E402

# The registered grid. Nothing outside this table is scored: a grid that grows after the numbers
# are seen is a search over criteria.
WEIGHTINGS: dict[str, dict[str, float]] = {
    "W1": {"count": 1.0, "radius": 1.0, "spacing": 1.0},
    "W2": {"count": 1.0, "radius": 1.0, "spacing": 2.0},
    "W3": {"count": 1.0, "radius": 1.0, "spacing": 4.0},
    "W4": {"count": 1.0, "radius": 0.0, "spacing": 1.0},
    "W5": {"count": 1.0, "radius": 0.5, "spacing": 2.0},
}
CONTROL = "W1"
METHOD = "random"          # the only method whose evaluated set is independent of the weighting
PARAMETERS = ("rate", "adhesion")


def reselect(replicate: dict, weights: dict[str, float], truth: np.ndarray) -> dict:
    """Re-score one replicate's evaluated points and take the new argmin. No engine involved."""
    observed = Observation(**replicate["observation"])
    points, scores = [], []
    for evaluation in replicate["methods"][METHOD]["evaluations"]:
        if not evaluation["ok"]:
            continue                                  # a void run stays void at every weighting
        points.append([evaluation["rate"], evaluation["adhesion"]])
        scores.append(score(observed, Observation(**evaluation["observation"]), weights=weights))
    points, scores = np.array(points, float), np.array(scores, float)
    best = int(np.argmin(scores))
    errors = relative_error(points[best], truth)
    return {
        "replicate": replicate["replicate"],
        "evaluated": len(scores),
        "best_point": points[best].tolist(),
        "best_score": float(scores[best]),
        "relative_error": errors.tolist(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).parent / "results_r2.json")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results_r3_arm_a.json")
    arguments = parser.parse_args(argv)

    if arguments.out.exists():
        print(f"{arguments.out} already exists; give --out another path", file=sys.stderr)
        return 1

    source = json.loads(arguments.results.read_text())
    if source["registered"] != "R2":
        print(f"{arguments.results} registers {source['registered']}, not R2", file=sys.stderr)
        return 1
    truth = np.array(source["truth"]["point"], float)

    table = {
        name: [reselect(replicate, weights, truth) for replicate in source["replicates"]]
        for name, weights in WEIGHTINGS.items()
    }

    # ---- the gate: W1 must reproduce the run it re-scores, exactly -------------------------
    failures = []
    for recomputed, replicate in zip(table[CONTROL], source["replicates"], strict=True):
        ran = replicate["methods"][METHOD]
        if not np.array_equal(recomputed["best_point"], np.array(ran["best_point"], float)):
            failures.append(f"replicate {recomputed['replicate']}: point {recomputed['best_point']}"
                            f" re-scored, {ran['best_point']} ran")
        if not np.array_equal(
            np.array(recomputed["relative_error"]), np.array(ran["relative_error"], float)
        ):
            failures.append(f"replicate {recomputed['replicate']}: error differs")
    if failures:
        print("ARM A GATE FAILED — the re-scoring does not reproduce R2 at W1:", file=sys.stderr)
        for line in failures:
            print(f"  {line}", file=sys.stderr)
        print(
            "\nEvery number this arm would produce is then measuring its own bug, and the "
            "selection it feeds arm B is void. Nothing is written.",
            file=sys.stderr,
        )
        return 2
    print(f"gate: W1 reproduces R2's {METHOD} result for all {len(table[CONTROL])} replicates,"
          " point and error, exactly.")

    # ---- the reads, and the registered selection -------------------------------------------
    control_points = {row["replicate"]: row["best_point"] for row in table[CONTROL]}
    summary = {}
    for name, rows in table.items():
        errors = np.array([row["relative_error"] for row in rows], float)
        changed = [row["replicate"] for row in rows
                   if row["best_point"] != control_points[row["replicate"]]]
        summary[name] = {
            "weights": WEIGHTINGS[name],
            "mean": dict(zip(PARAMETERS, errors.mean(axis=0).tolist(), strict=True)),
            "sd": dict(zip(PARAMETERS, errors.std(axis=0, ddof=1).tolist(), strict=True)),
            "changed_from_control": changed,
            "per_replicate": rows,
        }

    print(f"\narm A — {METHOD} search re-scored, 5 replicates, 0 engine calls")
    print(f"{'':4s} {'count':>6s} {'radius':>7s} {'spacing':>8s}   "
          f"{'rate':>15s} {'adhesion':>15s}   changed vs W1")
    for name, row in summary.items():
        w = row["weights"]
        print(f"{name:4s} {w['count']:6.1f} {w['radius']:7.1f} {w['spacing']:8.1f}   "
              f"{row['mean']['rate']:7.3f} +-{row['sd']['rate']:5.3f} "
              f"{row['mean']['adhesion']:7.3f} +-{row['sd']['adhesion']:5.3f}   "
              f"{row['changed_from_control'] if name != CONTROL else '(control)'}")

    ceiling = summary[CONTROL]["mean"]["adhesion"]
    eligible = [n for n, row in summary.items() if row["mean"]["adhesion"] <= ceiling]
    print(f"\nadhesion ceiling (W1): {ceiling:.3f} -> eligible {eligible}")
    if not eligible:
        selected = None
        print("no weighting holds the adhesion at or below W1: the registered selection rule "
              "yields nothing and R3's kill clause is the thing to read.")
    else:
        selected = min(
            eligible,
            key=lambda n: (summary[n]["mean"]["rate"], WEIGHTINGS[n]["spacing"]),
        )
        print(f"selected for arm B: {selected} {WEIGHTINGS[selected]} — "
              f"rate {summary[selected]['mean']['rate']:.3f}, "
              f"adhesion {summary[selected]['mean']['adhesion']:.3f}")

    # the kill clause, reported rather than judged here
    spread = summary[CONTROL]["sd"]["adhesion"]
    moved = [n for n, row in summary.items() if n != CONTROL
             and abs(row["mean"]["adhesion"] - ceiling) > spread]
    print(f"kill clause: a weighting must move the adhesion error outside +-1 sd ({spread:.3f}) "
          f"of W1's {ceiling:.3f}; outside: {moved or 'none'}")

    arguments.out.write_text(json.dumps({
        "registered": "R3",
        "arm": "A",
        "method": METHOD,
        "engine_calls": 0,
        "source": str(arguments.results),
        "source_engine": source["engine"],
        "truth": source["truth"]["point"],
        "gate": f"W1 reproduces R2's {METHOD} result exactly for all replicates",
        "weightings": WEIGHTINGS,
        "selected": selected,
        "selection_rule": "lowest rate error mean among weightings whose adhesion error mean is "
                          "at or below W1's; ties toward the smaller spacing weight",
        "kill_clause_moved_outside_one_sd": moved,
        "summary": summary,
    }, indent=2) + "\n")
    print(f"\nwritten {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
