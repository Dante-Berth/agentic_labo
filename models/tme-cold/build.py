"""Build the cold-tumor model: the same rules, on a domain large enough to hold a barrier.

**Why this model exists.** [IDEAS.md](../../IDEAS.md) asks whether a cold tumor can be driven hot,
and separates three phenotypes — desert, excluded, suppressed — which differ in *where* the immune
cells are, not in how many there are. `tme-nucleus` cannot hold that question: its domain is 64 µm
across, so a tumor, a barrier ring around it and an immune band outside the barrier do not fit.

**What is changed, and what is not.** The seven rules are the rules of `tme-nucleus`, unchanged.
The cell types and the substrates are the engine's, unchanged. Three things move:

1. **The domain**, from 64 µm to 256 µm, centred on the origin.
2. **The voxel**, from 1 µm to 2 µm — forced, not chosen. The cost of a domain is a plane in the
   voxel count, so 256 µm at dx = 1 would cost 8.5× the 64 µm model and dx = 5 would cost 1.2×;
   but `tumor_molecule` has a diffusion length of 4.5 µm, so at dx = 5 the tumor's own signal
   collapses into one voxel and takes the two macrophage rules that read it along. dx = 2 is the
   largest voxel that still resolves it, and it costs 1.8×. Measured, with the whole surface, in
   [experiments/2026-12-31_domain_cost/READING.md](../../experiments/2026-12-31_domain_cost/READING.md).
3. **The tumor is a disc of radius 20 µm** at a spacing of 2.5 µm, instead of a nucleus of radius
   8 µm at 1.8 µm, so that a ring at 26–32 µm sits outside a tumor rather than on top of it.

**What this model inherits and must declare.** The cytokine's diffusion length is 0.55 µm, below
any voxel this engine runs, so killing is contact-ranged — already true of `tme-nucleus` at dx = 1,
where the kill radius is one voxel. At dx = 2 that radius is 2 µm. The mechanism is the same and
its scale doubled; a study on this model states that rather than discovering it.

**The three phenotypes are three files, all declared.** `files/cells_desert.csv`,
`cells_excluded.csv` and `cells_suppressed.csv` are written here and their digests are declared in
`model.toml`, so gate D covers the arms and not only the reference. `files/cells.csv`, the file the
engine reads, is a copy of the desert arm; a study that wants another arm writes it over `cells.csv`
in the run's own directory, the way a calibration writes a parameter, and records which file it
wrote. The counts are held equal across the three — the same tumor disc, 48 T cells, 16
macrophages — so a difference between the arms is organisation and not number.

Run: `uv run python models/tme-cold/build.py --engine $PHYSICELL_ROOT`. It writes the three files
in `files/` and prints what it placed. It never writes the checkout.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np

from agentic_labo.backend.model import DECLARATION, measure, render_declaration
from agentic_labo.backend.settings import (
    block_of,
    enable_save,
    set_max_time,
    set_number,
    set_save_interval,
)
from agentic_labo.config import Engine
from agentic_labo.domain.layout import (
    Grid,
    distance_to,
    ellipse,
    hex_points,
    inside,
    shell,
    stack,
)

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"

# The geometry. Every radius is in µm, from the centre of the domain, which is the origin.
DOMAIN = (-128.0, 128.0, -128.0, 128.0)
VOXEL = 2.0
CENTRE = (0.0, 0.0)
TUMOR_RADIUS = 20.0
SPACING = 2.5
RING_BAND = (6.0, 12.0)        # outside the tumor's edge: 26–32 µm from the centre
DESERT_BAND = (50.0, 80.0)     # 70–100 µm from the centre: far from everything
T_CELLS = 48
MACROPHAGES = 16
LAYOUT_SEED = 11

# 24 simulated hours. The engine runs four episodes per call, so one call is 96 simulated hours.
MINUTES = 1440.0
SAVE_EVERY = 60.0

RULES = (
    "macrophage,tumor_molecule,increases,pro_tumoral_factor secretion,10,0.5,1,0",
    "macrophage,drug_1,decreases,pro_tumoral_factor secretion,0.,0.5,4,0",
    "macrophage,drug_1,increases,anti_tumoral_factor secretion,10,0.5,4,0",
    "macrophage,tumor_molecule,decreases,anti_tumoral_factor secretion,0,0.5,1,0",
    "macrophage,tumor_molecule,decreases,migration speed,0.0001,0.5,4,0",
    "tumor,cytokine,increases,apoptosis,1,0.5,4,0",
    "tumor,pressure,decreases,cycle entry,0,1.2,3,0",
)

HEADER = "x,y,z,type,volume,cycle entry,custom:GFP,custom:sample"


def grid() -> Grid:
    """The layout raster. Its step resolves the shapes and is not the diffusion voxel."""
    return Grid(*DOMAIN, step=1.0)


def tumor_disc(raster: Grid) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The tumor's sites, the hex candidates around it, and the distance to its edge."""
    disc = ellipse(raster, CENTRE[0], CENTRE[1], TUMOR_RADIUS, TUMOR_RADIUS)
    candidates = hex_points(raster, SPACING)
    return inside(raster, disc, candidates), candidates, distance_to(raster, disc)


def pick(band: np.ndarray, count: int, generator: np.random.Generator, *, what: str) -> np.ndarray:
    if len(band) < count:
        raise RuntimeError(f"the band for {what} holds {len(band)} sites, fewer than {count}")
    return band[generator.permutation(len(band))[:count]]


def desert(raster: Grid) -> dict[str, np.ndarray]:
    """Both immune populations far outside: nothing is near the tumor, and nothing blocks them."""
    tumor, candidates, distance = tumor_disc(raster)
    far = shell(raster, distance, candidates, *DESERT_BAND)
    generator = np.random.default_rng(LAYOUT_SEED)
    chosen = pick(far, T_CELLS + MACROPHAGES, generator, what="the desert band")
    return {
        "tumor": tumor,
        "t_cell": chosen[:T_CELLS],
        "macrophage": chosen[T_CELLS:],
    }


def excluded(raster: Grid) -> dict[str, np.ndarray]:
    """A sparse macrophage ring between the tumor and the T cells, which stay outside it.

    Sixteen cells on a ring of radius 26–32 µm cover about 270 µm of a 180 µm circumference, so
    the ring is a barrier only in the sense that a T cell crossing it meets a macrophage; it is not
    a wall. This is the simplification a study on this model states: one ring of macrophages
    standing in for a fibroblast barrier the engine's cell types do not hold.
    """
    tumor, candidates, distance = tumor_disc(raster)
    generator = np.random.default_rng(LAYOUT_SEED)
    ring = shell(raster, distance, candidates, *RING_BAND)
    outside = shell(raster, distance, candidates, 20.0, 40.0)
    return {
        "tumor": tumor,
        "t_cell": pick(outside, T_CELLS, generator, what="the band outside the ring"),
        "macrophage": pick(ring, MACROPHAGES, generator, what="the ring"),
    }


def suppressed(raster: Grid) -> dict[str, np.ndarray]:
    """Macrophages mixed inside the tumor, T cells at its rim: the immune cells arrived and lost.

    The macrophages sit on a lattice shifted by half a spacing, so the tumor keeps all its sites
    and the three arms carry the same counts. The cells overlap, as they already do at the 2.5 µm
    spacing of the disc itself; the engine's mechanics separate them over the first minutes.
    """
    tumor, candidates, distance = tumor_disc(raster)
    shifted = Grid(
        DOMAIN[0] + SPACING / 2, DOMAIN[1] + SPACING / 2,
        DOMAIN[2] + SPACING / 3, DOMAIN[3] + SPACING / 3,
        step=1.0,
    )
    interstitial = hex_points(shifted, SPACING)
    inner = inside(shifted, ellipse(shifted, CENTRE[0], CENTRE[1], 18.0, 18.0), interstitial)
    generator = np.random.default_rng(LAYOUT_SEED)
    rim = shell(raster, distance, candidates, 2.0, 8.0)
    return {
        "tumor": tumor,
        "t_cell": pick(rim, T_CELLS, generator, what="the tumor rim"),
        "macrophage": pick(inner, MACROPHAGES, generator, what="the tumor's interior"),
    }


PHENOTYPES = {"desert": desert, "excluded": excluded, "suppressed": suppressed}
REFERENCE = "desert"


def settings(stock: Path, destination: Path) -> Path:
    """Copy the engine's settings and write the domain, the voxel and the horizon into the copy."""
    text = stock.read_text(encoding="utf-8")
    for element, value in (
        ("x_min", DOMAIN[0]), ("x_max", DOMAIN[1]),
        ("y_min", DOMAIN[2]), ("y_max", DOMAIN[3]),
        ("dx", VOXEL), ("dy", VOXEL), ("dz", VOXEL),
    ):
        # Recomputed at every element: writing a number changes the file's length, so a span taken
        # once slides off the block after the first rewrite.
        text = set_number(text, element, value, span=block_of(text, "domain"))
    text = set_max_time(text, MINUTES)
    text = set_save_interval(text, SAVE_EVERY, section="full_data")
    text = set_save_interval(text, SAVE_EVERY, section="SVG")
    text = enable_save(text, False, section="SVG")
    destination.write_text(text, encoding="utf-8")
    return destination


def declare(engine_root: Path, episodes_per_call: int) -> Path:
    """Write `model.toml` from the files that are on disk right now. Generated, never typed.

    `backend.model capture` is the usual route, and it refuses to write into a folder that already
    exists — rightly, since a capture must never overwrite a saved model. This folder exists before
    its declaration does, because the files are built here. So the declaration is rendered by the
    same two functions a capture uses, over the same measurement, rather than copied by hand: the
    one error gate D has caught so far was a hand-typed cell count.
    """
    declaration = HERE / DECLARATION
    measured = measure(
        engine=Engine(root=engine_root, branch="", commit="", dirty=False),
        settings=FILES / "PhysiCell_settings.xml",
        rules=FILES / "cell_rules.csv",
        cells=FILES / "cells.csv",
        episodes_per_call=episodes_per_call,
        variants={name: FILES / f"cells_{name}.csv" for name in PHENOTYPES},
    )
    declaration.write_text(
        render_declaration(
            HERE.name,
            measured,
            files_root="files",
            settings="PhysiCell_settings.xml",
            rules="cell_rules.csv",
            cells="cells.csv",
            note=(
                "The three arms differ in cell placement only; counts are equal across them.\n"
                "cells.csv is a copy of the reference arm, which is the file the engine reads."
            ),
            generator="`models/tme-cold/build.py`",
        ),
        encoding="utf-8",
    )
    return declaration


def as_csv(groups: dict[str, np.ndarray]) -> str:
    """The cells file. No trailing newline, the same shape as the file this model derives from."""
    layout = stack(groups)
    lines = [HEADER]
    for (x, y), label in zip(layout.positions, layout.labels, strict=True):
        lines.append(f"{x:.6f},{y:.6f},0.0,{label}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        type=Path,
        default=Path(os.environ["PHYSICELL_ROOT"]) if os.environ.get("PHYSICELL_ROOT") else None,
        help="the PhysiCell checkout the settings XML is copied from; it is read, never written",
    )
    parser.add_argument(
        "--episodes-per-call",
        type=int,
        default=4,
        help="how many episodes one engine call runs on this checkout; a price, not a detail",
    )
    arguments = parser.parse_args()

    FILES.mkdir(exist_ok=True)
    raster = grid()
    built = {name: build(raster) for name, build in PHENOTYPES.items()}

    for name, groups in built.items():
        (FILES / f"cells_{name}.csv").write_text(as_csv(groups))
    (FILES / "cells.csv").write_text(as_csv(built[REFERENCE]))
    (FILES / "cell_rules.csv").write_text("\n".join(RULES) + "\n")

    stock = (arguments.engine / "config" / "PhysiCell_settings.xml") if arguments.engine else None
    if stock and stock.is_file():
        settings(stock, FILES / "PhysiCell_settings.xml")
        print(f"settings copied from {stock} and rewritten: {DOMAIN} µm, dx {VOXEL}, "
              f"{MINUTES:.0f} min")
    else:
        print("settings NOT written: pass --engine or set PHYSICELL_ROOT", file=sys.stderr)
        return 1

    for name, groups in built.items():
        layout = stack(groups)
        counts = layout.counts()
        print(f"{name} ({len(layout.labels)} cells)")
        for label, points in layout.groups().items():
            radius = np.hypot(points[:, 0] - CENTRE[0], points[:, 1] - CENTRE[1])
            print(
                f"  {label:>11} n={counts[label]:4d} r={radius.min():6.2f}..{radius.max():6.2f} "
                f"Rg={math.sqrt(float((radius**2).mean())):.2f}"
            )
    written = declare(arguments.engine, arguments.episodes_per_call)
    print(f"{len(RULES)} rules, reference IC (cells.csv) = {REFERENCE}")
    print(f"declaration generated: {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
