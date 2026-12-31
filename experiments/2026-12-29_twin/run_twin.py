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
from agentic_labo.backend.model import open_study, resolve_files  # noqa: E402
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
TRUTH = np.array([2.5e-3, 1.0])         # R1's, R2's and R3's; R4 moves it with --truth

# The centre of the prior, which is a policy that spends no engine time: "return the middle".
# R1's truth sat at u = 0.474 of its own prior, so this constant beat every method of every study
# on the adhesion, and no ranking in R1, R2 or R3 is interpretable because of it. It is registered
# as R4's second control. Its error is a function of two points and needs no run, which is the
# whole reason a study that does not score it has no excuse.
PRIOR_CENTRE = np.array([np.sqrt(1.0e-3 * 4.0e-3), (0.1 + 2.0) / 2])   # log centre, then linear
METHODS = {"random": RandomSearch, "evolution": EvolutionSearch}
NOISE_SEED = 1000                                   # replicate r draws its noise from NOISE_SEED+r
SEARCH_SEED = 2000                                  # and searches from SEARCH_SEED+r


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
    model,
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
                model=model,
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
                "gate_d": entry.result.gate_d if entry.ok and entry.result else None,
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
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="run against an engine checkout with uncommitted changes (the commit then names "
        "bytes that were not the ones built)",
    )
    parser.add_argument("--study", default="R1", help="the PREREG.md section this run answers")
    parser.add_argument(
        "--model", default="tme-three-type", help="the models/ declaration this study drives"
    )
    parser.add_argument("--out", type=Path, default=HERE / "results.json")
    parser.add_argument(
        "--truth",
        default=None,
        help="rate,adhesion of the synthetic truth. The default is R1's, which R2 and R3 "
        "reproduce. R4 moves it off the prior's centre, which is the whole point of R4: a "
        "truth at the centre of its own prior flatters any method that draws from the prior.",
    )
    arguments = parser.parse_args()

    truth_point = TRUTH if arguments.truth is None else np.array(
        [float(piece) for piece in arguments.truth.split(",")], float
    )
    if truth_point.shape != (2,) or not np.all(
        (SPACE.low <= truth_point) & (truth_point <= SPACE.high)
    ):
        print(f"{truth_point} is not a point inside the prior", file=sys.stderr)
        return 1

    if arguments.out.exists():
        # A finished study's numbers are committed. Overwriting them after 2.5 h of engine time
        # would leave no way to tell which run produced which number.
        print(f"{arguments.out} already exists; give --out another path", file=sys.stderr)
        return 1

    found = engine()
    if not found.is_built:
        print(f"{found.project} is not built; run make in {found.root}", file=sys.stderr)
        return 1
    if found.dirty and not arguments.allow_dirty:
        # The commit recorded in every result file is then a name for bytes that were not the ones
        # built. Printing the flag and running anyway, which is what R1 and R2 did, records the
        # problem without acting on it.
        print(
            f"{found.root} has uncommitted changes; the commit {found.commit[:8]} would name "
            f"bytes that are not the ones built. Commit them, or pass --allow-dirty.",
            file=sys.stderr,
        )
        return 1
    work = arguments.work
    record = work / "record"
    work.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    print(f"engine {found.branch}@{found.commit[:8]} dirty={found.dirty}", flush=True)

    # --- gate D, once, before any engine time is spent -------------------------------------
    # The digests are confronted here and not per call, because every call deliberately rewrites
    # the settings XML. What this establishes is that the files the study *starts from* are the
    # declared ones; after that, every parameter written is a parameter the study chose.
    declaration, declaration_report = open_study(
        arguments.model, engine=found, models_root=HERE.parents[1] / "models"
    )
    print(
        f"gate D: {declaration.describe()}, {declaration.episodes_per_call} episode(s) per call, "
        f"{len(declaration_report.found_digests)} digest(s) confronted, "
        f"{declaration_report.found_rule_count} rule(s) declared and found",
        flush=True,
    )

    # The study starts from the files the gate just confronted, and not from `stock_configuration`.
    # For a borrowed model the two are the same three paths, which is why R1 and R2 never noticed
    # that they are not the same *statement*: gate D blessed <engine>/config and the study then read
    # <engine>/config because it was written to. An owned model lives in `models/<name>/files`, so a
    # study still calling `stock_configuration` would drive the checkout while the gate certified
    # the owned copy -- a green gate over the wrong bytes, which is the one failure gate D exists to
    # make impossible.
    stock = resolve_files(declaration, engine_root=found.root)
    print(f"files: {stock[0].parent}", flush=True)

    # --- the truth, once -----------------------------------------------------------------
    truth_xml = written_settings(
        stock[0],
        work / "inputs" / "truth.xml",
        rate=float(truth_point[0]),
        adhesion=float(truth_point[1]),
    )
    truth_spec = spec_for(
        "truth",
        directory=work / "runs" / "truth",
        settings_xml=truth_xml,
        rules_csv=stock[1],
        cells_csv=stock[2],
        model=declaration,
    )
    truth_report = run_batch(
        found, [truth_spec], workers=1, timeout=arguments.timeout, record=record
    )
    if not truth_report.done:
        failed = truth_report.entries[0].attempts[-1].error
        print(f"the truth run failed: {failed}", file=sys.stderr)
        return 1
    truth = observe(Path(truth_report.done[0].result.directory), truth_xml)
    print(f"truth at {truth_point}: counts {truth.counts}, "
          f"radii {[round(r, 2) for r in truth.radii]}, "
          f"spacings {[round(s, 3) for s in truth.spacings]}",
          flush=True)

    results = {
        "registered": arguments.study,
        "engine": {"branch": found.branch, "commit": found.commit, "dirty": found.dirty},
        # The chain result -> model -> bytes, closed in the result file itself. R1 and R2 recorded
        # the engine and not the model, so neither of their numbers can name what it was measured on
        # without reading a commit date.
        "model": {
            "name": declaration.name,
            "engine": declaration.engine,
            "engine_version": declaration.engine_version,
            "episodes_per_call": declaration.episodes_per_call,
            "borrowed_from": declaration.files_root if declaration.borrowed else None,
            "digests": declaration_report.found_digests,
            "gate_d_ok": declaration_report.ok,
        },
        "space": {"names": list(SPACE.names), "low": SPACE.low.tolist(),
                  "high": SPACE.high.tolist()},
        "truth": {"point": truth_point.tolist(), "observation": truth.as_dict()},
        # The second control of R4, scored here because it costs nothing to score
        # and because R1, R2 and R3 each reported a ranking that it would have
        # overturned. "Return the middle of the prior" spends zero engine calls.
        "prior_centre_control": {
            "point": PRIOR_CENTRE.tolist(),
            "relative_error": relative_error(PRIOR_CENTRE, truth_point).tolist(),
        },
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
                    model=declaration,
                ),
                budget=arguments.budget,
            )
            errors = relative_error(result.best_point, truth_point)
            control_errors = relative_error(result.control_point, truth_point)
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
