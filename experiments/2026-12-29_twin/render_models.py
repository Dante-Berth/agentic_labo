"""Render both models at R1's truth, as PhysiCell draws them, for the figures beside it.

Two engine calls, SVG on, one frame every 30 minutes over the registered 720-minute horizon, so
25 frames each. Nothing here is a study and nothing here is read by one: no number in PREREG.md,
RESEARCH_LOG.md or any result file comes from this script. It exists so that the model change can
be looked at and not only read, which is why it still passes the declaration to `spec_for` -- a
picture of the wrong bytes is as wrong as a number from them.

**Why the engine's own SVG and not a plotting library.** `domain/`, `summaries/` and `explore/`
are pure numpy and scipy on purpose, and a figure is not a reason to widen that. The engine
already draws the cells; this script runs it, and ImageMagick and ffmpeg finish the job:

    uv run python experiments/2026-12-29_twin/render_models.py
    # then, per model and per frame, crop off the SVG's own caption and rasterise:
    convert -density 1200 -background white -flatten snapshot0000NN.svg \
            -crop 787x712+0+50 +repage -resize 520x520 NN.png
    # the four biopsy frames side by side, one row per model -> figures/models.png
    montage ..._06.png ..._12.png ..._18.png ..._24.png -tile 4x1 -geometry +6+6 row.png
    # and the film -> figures/models.mp4
    ffmpeg -framerate 4 -pattern_type glob -i 'pair-*.png' \
           -vf "scale=1080:-2,format=yuv420p" -c:v libx264 -crf 20 models.mp4

The caption the SVG carries is cropped away rather than kept, because ImageMagick's SVG renderer
overlaps its glyphs; the labels in the figure are written back on with `-annotate`.

`figures/extent_channel.png` is the radius of gyration of both runs over all 25 frames, with
a band at the declared radius noise of 1.0 um. It is drawn with `xy`, a Rust-backed charting
engine, outside this project's environment (`uv run --no-project --with xy`): it renders headless
on a machine with no GPU, and keeping it out of the project is what stops a figure from becoming
a dependency of the library.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]          # never an absolute path: the README says "point it at your model"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from twin import SIMULATION_SEED, TUMOR, spec_for  # noqa: E402

from agentic_labo.backend.batch import run_batch  # noqa: E402
from agentic_labo.backend.model import open_study, resolve_files  # noqa: E402
from agentic_labo.backend.settings import (  # noqa: E402
    enable_save,
    set_cell_parameter,
    set_max_time,
    set_save_interval,
    set_seed,
)
from agentic_labo.config import engine  # noqa: E402

WORK = Path(os.environ.get("RENDER_WORK", "/tmp/render"))
MODELS = ("tme-three-type", "tme-nucleus")
RATE, ADHESION = 2.5e-3, 1.0
HORIZON, INTERVAL = 720.0, 30.0                     # 25 frames, enough for a short film


def main() -> int:
    found = engine()
    print(f"engine {found.branch}@{found.commit[:8]} dirty={found.dirty}", flush=True)
    specs, names = [], []
    for name in MODELS:
        declaration, report = open_study(name, engine=found, models_root=REPO / "models")
        print(
            f"gate D: {name} [physicell {report.found_engine_version}], "
            f"{len(report.found_digests)} digest(s), {report.found_rule_count} rule(s)",
            flush=True,
        )
        settings_xml, rules_csv, cells_csv = resolve_files(declaration, engine_root=found.root)
        text = settings_xml.read_text()
        text = set_cell_parameter(text, cell_type=TUMOR, element="rate", value=RATE)
        text = set_cell_parameter(
            text, cell_type=TUMOR, element="cell_cell_adhesion_strength", value=ADHESION
        )
        text = set_seed(text, SIMULATION_SEED)
        text = set_max_time(text, HORIZON)
        text = set_save_interval(text, INTERVAL, section="full_data")
        text = set_save_interval(text, INTERVAL, section="SVG")
        text = enable_save(text, True, section="SVG")
        written = WORK / "inputs" / f"{name}.xml"
        written.parent.mkdir(parents=True, exist_ok=True)
        written.write_text(text)
        specs.append(
            spec_for(
                name,
                directory=WORK / "runs" / name,
                settings_xml=written,
                rules_csv=rules_csv,
                cells_csv=cells_csv,
                model=declaration,
            )
        )
        names.append(name)

    report = run_batch(found, specs, workers=2, timeout=900.0, record=WORK / "cost.csv")
    for entry, name in zip(report.entries, names, strict=True):
        print(f"{name}: ok={entry.ok} {entry.seconds:.1f} s", flush=True)
        if not entry.ok:
            continue
        episode = Path(entry.result.directory) / "output" / "episode00000000"
        svgs = sorted(episode.glob("snapshot*.svg"))
        print(f"  {len(svgs)} svg frames in {episode}", flush=True)
        out = WORK / "frames" / name
        out.mkdir(parents=True, exist_ok=True)
        for index, svg in enumerate(svgs):
            subprocess.run(
                ["convert", "-density", "150", "-background", "white", "-flatten",
                 str(svg), str(out / f"{index:04d}.png")],
                check=True,
            )
        print(f"  png written to {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
