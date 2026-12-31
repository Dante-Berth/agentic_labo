"""What a larger domain costs, measured, before a larger domain is chosen.

**A call is not an episode.** This engine runs `episodes_per_call` episodes per call — four on this
checkout — so a call at `max_time = 60` simulates four hours, not one. The first version of this
script divided a call's wall time by one hour and labelled the quotient "seconds per simulated
hour", which overstated the price of every point by a factor of four. The count is now read from
the output tree and refused if it disagrees with the model's declaration. The field exists in
`model.toml` for exactly this reason, and this script read it and ignored it.

`IDEAS.md` asks for a cold-tumor model that can hold a barrier ring, which the 64 µm box cannot:
it needs several hundred µm. The size cannot be picked from taste, because the cost of a domain is
a product of two numbers that pull in opposite directions — the voxel count grows as
`(size/dx)**2`, and `dx` is bounded above by the diffusion length a gradient has to be resolved at
(LAW L9). This script measures the surface rather than arguing about it.

It is instrumentation, not a study: no registration, no hypothesis, no arm. It takes the cells and
the rules of `models/tme-nucleus` unchanged, so the cell count is held fixed and what moves is the
mesh alone. The domain is re-centred on those cells at every size, so the cells stay in the middle
instead of drifting into a corner where mechanics has no neighbours.

What it does not measure: how the cost grows with the cell count, which a larger model will also
pay. That is a separate run and is named as missing in the result file.

    uv run python experiments/2026-12-31_domain_cost/measure_domain_cost.py --out results.json
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

from agentic_labo.backend.batch import RunSpec, run_batch
from agentic_labo.backend.model import check_episodes, open_study
from agentic_labo.backend.settings import (
    block_of,
    enable_save,
    set_max_time,
    set_number,
    set_save_interval,
)
from agentic_labo.config import engine

REPO = Path(__file__).resolve().parents[2]
MODEL = REPO / "models" / "tme-nucleus" / "files"
CENTRE = 31.5  # the layout's centre, from models/tme-nucleus/build.py

SIZES = (64.0, 128.0, 256.0, 400.0)
SPACINGS = (1.0, 2.0, 5.0, 10.0, 20.0)
MINUTES = 60.0  # one simulated hour: long enough to leave the start-up transient behind


def written(stock: Path, destination: Path, *, size: float, dx: float) -> Path:
    """One settings file at this size and this voxel size, saving nothing it does not need."""
    text = stock.read_text(encoding="utf-8")
    half = size / 2.0
    for element, value in (
        ("x_min", CENTRE - half), ("x_max", CENTRE + half),
        ("y_min", CENTRE - half), ("y_max", CENTRE + half),
        ("dx", dx), ("dy", dx), ("dz", dx),
    ):
        # The span is recomputed at every element: writing a number changes the file's length,
        # so a span taken once would slide off the block after the first rewrite.
        text = set_number(text, element, value, span=block_of(text, "domain"))
    text = set_max_time(text, MINUTES)
    # Saving frames is a disk cost that grows with the mesh too; it would be measured as compute.
    text = set_save_interval(text, MINUTES, section="full_data")
    text = set_save_interval(text, MINUTES, section="SVG")
    text = enable_save(text, False, section="SVG")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=None)
    parser.add_argument("--core", type=int, default=0, help="the P core every run is pinned to")
    parser.add_argument("--timeout", type=float, default=1800.0)
    arguments = parser.parse_args()

    this_engine = engine()
    # Gate D, once, before any engine time: a timing taken on a model that is not the declared
    # model is a timing of nothing. Instrumentation does not exempt a script from this — the
    # repository's own invariant refuses a `run_batch` call with no declaration behind it.
    declaration, gate_d = open_study(
        "tme-nucleus", engine=this_engine, models_root=REPO / "models"
    )
    work = arguments.work or (REPO / "experiments" / "2026-12-31_domain_cost" / "work")
    stock = MODEL / "PhysiCell_settings.xml"

    specs, design = [], {}
    for size in SIZES:
        for dx in SPACINGS:
            if size / dx < 8:            # fewer than 8 voxels a side is not a mesh, it is a cell
                continue
            name = f"d{int(size)}_x{dx:g}".replace(".", "p")
            specs.append(
                RunSpec(
                    name=name,
                    directory=work / "runs" / name,
                    settings_xml=written(stock, work / "inputs" / f"{name}.xml", size=size, dx=dx),
                    rules_csv=MODEL / "cell_rules.csv",
                    extra_config=(MODEL / "cells.csv",),
                    model=declaration,
                )
            )
            design[name] = {"size_um": size, "dx_um": dx, "voxels": int((size / dx) ** 2)}

    started = time.monotonic()
    # One at a time, pinned: a timing taken while the cores are shared is a timing of the sharing.
    report = run_batch(
        this_engine,
        specs,
        workers=1,
        cores=(arguments.core,),
        timeout=arguments.timeout,
        record=work / "record",
    )
    wall = time.monotonic() - started

    # Measured, not assumed: counted from the output tree of the first call that succeeded, and
    # refused by `check_episodes` if it disagrees with what the model declares.
    first = next((e for e in report.entries if e.ok), None)
    if first is None:
        print("every call failed; there is nothing to price", flush=True)
        return 1
    episodes = check_episodes(work / "runs" / first.name, declaration)

    measurements = {}
    for entry in report.entries:
        block = dict(design[entry.name])
        block["ok"] = entry.ok
        block["seconds_per_call"] = entry.seconds if entry.ok else None
        # One call is not one episode. This engine's `main.cpp` loops `episodes_per_call` times,
        # and the model declares how many; dividing a call's wall by its `max_time` alone prices
        # one episode at the cost of all of them. The first version of this script did exactly
        # that and overstated every number in the table by the factor declared here.
        block["episodes"] = episodes if entry.ok else None
        block["seconds_per_simulated_hour"] = (
            entry.seconds / (episodes * MINUTES / 60.0) if entry.ok else None
        )
        measurements[entry.name] = block

    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    arguments.out.write_text(
        json.dumps(
            {
                "what": "the wall cost of a 2D domain, by size and voxel size",
                "engine_calls": len(specs),
                "why_unregistered": (
                    "instrumentation: it fixes a design number before a study is registered, and "
                    "it tests no hypothesis"
                ),
                "engine": {
                    "branch": this_engine.branch,
                    "commit": this_engine.commit,
                    "dirty": this_engine.dirty,
                },
                "model": {
                    "name": declaration.name,
                    "note": "cells and rules unchanged; only the mesh moves",
                    "digests": gate_d.found_digests,
                    "gate_d_ok": gate_d.ok,
                },
                "host": {"node": platform.node(), "machine": platform.machine()},
                "simulated_minutes_per_episode": MINUTES,
                "episodes_per_call": episodes,
                "threads": 1,
                "pinned_core": arguments.core,
                "not_measured": [
                    "how the cost grows with the cell count, which a larger model also pays",
                    "3D, which this repository has never run",
                    "more than one OpenMP thread",
                ],
                "runs": measurements,
                "wall_seconds": wall,
            },
            indent=2,
        )
    )
    print(f"{len(measurements)} runs, {wall:.0f} s wall -> {arguments.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
