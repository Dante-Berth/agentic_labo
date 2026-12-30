"""Run a synthetic-twin study: five replicates, two methods, equal budget.

Which study is `--study`, and it names the section of [PREREG.md](../../PREREG.md) that fixed
the reading beforehand. R1 ran the count and radius channels; R2 adds the spacing channel and is
paired against R1 point for point -- same truth, prior, horizon, biopsy times, simulation seed,
budget, noise seeds and search seeds, with the spacing noise drawn after the first two so R1's
draws stay bit-identical. The pairing is what lets R2 ask a per-replicate question.

    uv run python experiments/2026-12-29_twin/run_twin.py --work /somewhere/with/space

What it does, in order: run the truth once; draw one noisy pseudo-biopsy series per replicate;
give each method the same budget on the same series; write every number the study registered into
the `--out` file, and every engine call into `cost.csv`.

**The frames are deleted as they are read.** One call writes up to 55 MB of cell matrices and the
full design is 400 calls. The observation is four times three numbers; keeping 22 GB of matrices to
hold forty numbers would be a disk full and nothing else. `run.json` and `stdout.log` are kept, so
gate A's verdict on every call survives. `--keep` turns the deletion off.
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
    HORIZON,
    Observation,
    observe,
    score,
    spec_for,
    with_measurement_noise,
    written_settings,
)

from agentic_labo.backend.batch import run_batch  # noqa: E402
from agentic_labo.config import engine  # noqa: E402
from agentic_labo.explore import (  # noqa: E402
    EvolutionSearch,
    Parameter,
    RandomSearch,
    Space,
    relative_error,
    run_search,
)

SPACE = Space(
    (
        Parameter(name="rate", low=1.0e-3, high=4.0e-3, log=True),
        Parameter(name="adhesion", low=0.1, high=2.0),
    )
)
TRUTH = np.array([2.5e-3, 1.0])
METHODS = {"random": RandomSearch, "evolution": EvolutionSearch}
NOISE_SEED = 1000                                   # replicate r draws its noise from NOISE_SEED+r
SEARCH_SEED = 2000                                  # and searches from SEARCH_SEED+r


def stock_configuration(root: Path) -> tuple[Path, Path, Path]:
    config = root / "config"
    return config / "PhysiCell_settings.xml", config / "cell_rules.csv", config / "cells.csv"


def prune(directory: Path) -> None:
    """Drop the frames, keep the record. Gate A's verdict is in run.json, not in the matrices."""
    shutil.rmtree(directory / "output", ignore_errors=True)


def evaluate_points(
    points: np.ndarray,
    *,
    found,
    work: Path,
    record: Path,
    tag: str,
    stock: tuple[Path, Path, Path],
    workers: int,
    keep: bool,
    timeout: float,
    observed: Observation,
    seen: list,
) -> np.ndarray:
    """Run one batch of proposals and score each one. A refused run scores infinity, not nothing."""
    settings_xml, rules_csv, cells_csv = stock
    specs, prepared = [], []
    for index, (rate, adhesion) in enumerate(np.atleast_2d(points)):
        name = f"{tag}_{len(seen) + index:03d}"
        written = written_settings(
            settings_xml,
            work / "inputs" / f"{name}.xml",
            rate=float(rate),
            adhesion=float(adhesion),
        )
        specs.append(
            spec_for(
                name,
                directory=work / "runs" / name,
                settings_xml=written,
                rules_csv=rules_csv,
                cells_csv=cells_csv,
            )
        )
        prepared.append((name, written, float(rate), float(adhesion)))

    report = run_batch(found, specs, workers=workers, timeout=timeout, record=record)
    scores = []
    for entry, (name, written, rate, adhesion) in zip(report.entries, prepared, strict=True):
        simulated = None
        if entry.ok:
            try:
                simulated = observe(Path(entry.result.directory), written)
            except Exception as unreadable:        # a run that finished and cannot be read
                print(f"  {name}: unreadable ({unreadable})", flush=True)
        value = score(observed, simulated)
        scores.append(value)
        seen.append(
            {
                "name": name,
                "rate": rate,
                "adhesion": adhesion,
                "score": value if np.isfinite(value) else None,
                "seconds": entry.seconds,
                "ok": entry.ok,
                "observation": simulated.as_dict() if simulated else None,
            }
        )
    if not keep:
        for spec in specs:
            prune(spec.directory)
    return np.array(scores, float)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="where the run tree is written")
    parser.add_argument(
        "--budget", type=int, default=40, help="engine calls per method and replicate"
    )
    parser.add_argument("--replicates", type=int, default=5)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--batch", type=int, default=6)
    parser.add_argument("--timeout", type=float, default=1800.0)
    parser.add_argument("--methods", default="random,evolution")
    parser.add_argument("--keep", action="store_true", help="keep the frames of every run")
    parser.add_argument("--study", default="R1", help="the PREREG.md section this run answers")
    parser.add_argument("--out", type=Path, default=HERE / "results.json")
    arguments = parser.parse_args()

    if arguments.out.exists():
        # A finished study's numbers are committed. Overwriting them after 2.5 h of engine time
        # would leave no way to tell which run produced which number.
        print(f"{arguments.out} already exists; give --out another path", file=sys.stderr)
        return 1

    found = engine()
    if not found.is_built:
        print(f"{found.project} is not built; run make in {found.root}", file=sys.stderr)
        return 1
    stock = stock_configuration(found.root)
    work = arguments.work
    record = work / "record"
    work.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    print(f"engine {found.branch}@{found.commit[:8]} dirty={found.dirty}", flush=True)

    # --- the truth, once -----------------------------------------------------------------
    truth_xml = written_settings(
        stock[0], work / "inputs" / "truth.xml", rate=float(TRUTH[0]), adhesion=float(TRUTH[1])
    )
    truth_spec = spec_for(
        "truth",
        directory=work / "runs" / "truth",
        settings_xml=truth_xml,
        rules_csv=stock[1],
        cells_csv=stock[2],
    )
    truth_report = run_batch(
        found, [truth_spec], workers=1, timeout=arguments.timeout, record=record
    )
    if not truth_report.done:
        failed = truth_report.entries[0].attempts[-1].error
        print(f"the truth run failed: {failed}", file=sys.stderr)
        return 1
    truth = observe(Path(truth_report.done[0].result.directory), truth_xml)
    print(f"truth at {TRUTH}: counts {truth.counts}, "
          f"radii {[round(r, 2) for r in truth.radii]}, "
          f"spacings {[round(s, 3) for s in truth.spacings]}",
          flush=True)

    results = {
        "registered": arguments.study,
        "engine": {"branch": found.branch, "commit": found.commit, "dirty": found.dirty},
        "space": {"names": list(SPACE.names), "low": SPACE.low.tolist(),
                  "high": SPACE.high.tolist()},
        "truth": {"point": TRUTH.tolist(), "observation": truth.as_dict()},
        "horizon": HORIZON,
        "biopsies": list(BIOPSIES),
        "budget": arguments.budget,
        "replicates": [],
    }

    wanted = [name.strip() for name in arguments.methods.split(",") if name.strip()]
    for replicate in range(arguments.replicates):
        noise_rng = np.random.default_rng(NOISE_SEED + replicate)
        observed = with_measurement_noise(truth, noise_rng)
        entry = {
            "replicate": replicate,
            "noise_seed": NOISE_SEED + replicate,
            "search_seed": SEARCH_SEED + replicate,
            "observation": observed.as_dict(),
            "methods": {},
        }
        results["replicates"].append(entry)
        for method in wanted:
            seen: list = []
            tag = f"r{replicate}_{method}"
            search = METHODS[method](
                SPACE, np.random.default_rng(SEARCH_SEED + replicate), batch=arguments.batch
            )
            result = run_search(
                search,
                lambda points, tag=tag, seen=seen, observed=observed: evaluate_points(
                    points,
                    found=found,
                    work=work,
                    record=record,
                    tag=tag,
                    stock=stock,
                    workers=arguments.workers,
                    keep=arguments.keep,
                    timeout=arguments.timeout,
                    observed=observed,
                    seen=seen,
                ),
                budget=arguments.budget,
            )
            errors = relative_error(result.best_point, TRUTH)
            control_errors = relative_error(result.control_point, TRUTH)
            entry["methods"][method] = {
                "best_point": result.best_point.tolist(),
                "best_score": result.best_score,
                "control_point": result.control_point.tolist(),
                "control_score": result.control_score,
                "relative_error": errors.tolist(),
                "control_relative_error": control_errors.tolist(),
                "calls": result.calls,
                "evaluations": seen,
            }
            print(
                f"replicate {replicate} {method}: best {result.best_point} "
                f"d={result.best_score:.3f}, error {np.round(errors, 3)} "
                f"against control {np.round(control_errors, 3)}",
                flush=True,
            )
            arguments.out.write_text(json.dumps(results, indent=2))

    results["wall_seconds"] = time.monotonic() - started
    arguments.out.write_text(json.dumps(results, indent=2))
    print(f"written {arguments.out} in {results['wall_seconds'] / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
