"""Build this model's three data files, so the layout is reproducible instead of typed.

**What this model changes, and why.** `tme-three-type`, which every result so far was measured on,
seeds all three cell types scattered over the whole 64 um domain: the tumor's 228 cells span x from
10.9 to 54.9 um, with a radius of gyration of 17.06 um and an outer radius of 24.09 um against a
domain half-width of 31.5 um. Growth then fills the gaps between cells that are already there, so
the tumor's spatial extent is pinned by the seeding and not by the growth: measured on that model's
own 399 evaluated points, three of the four radius channels are dead at 2 noise units and the
fourth reaches 2.93 for the rate and 0.78 for the adhesion; the screen is
`experiments/2026-12-29_twin/screen.py`.

The channel was not dead because the box was too small -- the tumor never reaches the wall -- and
not because the engine is wrong. It was dead because a cloud that fills the domain at t=0 has no
extent left to gain. This model seeds a compact nucleus instead, and adds the one rule that makes
growth stop against itself rather than against the wall:

    tumor, pressure, decreases, cycle entry

`half_max` is 1.2, which is a measurement and not a guess. The tumor's own pressure was read off
`tme-three-type`'s kept frames at the four registered biopsy times (mean over cells, 2026-12-31):
0.000, then 0.727 +/- 0.341, 0.927 +/- 0.453, 1.084 +/- 0.486, 1.452 +/- 0.673, with a maximum of
3.61 at the last. A `half_max` of 5, which another checkout of this engine carries, is above every
pressure this model ever reaches and would be a rule that does nothing. 1.2 sits just below the
mean pressure at the horizon, so cycle entry is unreduced early and roughly halved once the nucleus
is packed, which is the contact inhibition the extent channel needs to become readable.

**The immune cells are placed, not scattered over the domain.** They go in a band outside the
nucleus, which is also closer to what the model is a toy of. Their counts are unchanged (48 t cells,
16 macrophages) so that this model differs from `tme-three-type` in geometry and in one rule, and
not in how many cells of each type exist.

Run: `uv run python models/tme-nucleus/build.py`. It writes `files/cells.csv` and
`files/cell_rules.csv` and copies the settings XML from the engine checkout into `files/`, then
prints what it placed. It never writes the checkout.
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"
sys.path.insert(0, str(HERE.parents[1]))

from agentic_labo.domain.layout import (  # noqa: E402
    Grid,
    distance_to,
    ellipse,
    hex_points,
    inside,
    shell,
    stack,
)

# The domain of the settings XML this model copies: 0 to 63 um in x and y, 2D. Read, not assumed.
DOMAIN = (0.0, 63.0, 0.0, 63.0)
CENTRE = (31.5, 31.5)
NUCLEUS_RADIUS = 8.0
# Equilibrium spacing of cells of volume 3 um^3: radius 0.894 um, so centres about 1.8 um apart.
# tme-three-type's seeding is tighter than that (its spacing channel reads 1.16 to 1.34 um), which
# is one more way its cells start compressed.
SPACING = 1.8
IMMUNE_BAND = (3.0, 20.0)                            # um outside the nucleus edge
T_CELLS = 48
MACROPHAGES = 16
LAYOUT_SEED = 7
HEADER = "x,y,z,type,volume,cycle entry,custom:GFP,custom:sample"

RULES = (
    "macrophage,tumor_molecule,increases,pro_tumoral_factor secretion,10,0.5,1,0",
    "macrophage,drug_1,decreases,pro_tumoral_factor secretion,0.,0.5,4,0",
    "macrophage,drug_1,increases,anti_tumoral_factor secretion,10,0.5,4,0",
    "macrophage,tumor_molecule,decreases,anti_tumoral_factor secretion,0,0.5,1,0",
    "macrophage,tumor_molecule,decreases,migration speed,0.0001,0.5,4,0",
    "tumor,cytokine,increases,apoptosis,1,0.5,4,0",
    # The one added rule. Saturation 0: at saturating pressure, cycle entry goes to zero.
    "tumor,pressure,decreases,cycle entry,0,1.2,3,0",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        type=Path,
        default=Path(os.environ.get("PHYSICELL_ROOT", "")),
        help="the engine checkout to copy the settings XML from (read, never written)",
    )
    arguments = parser.parse_args()

    FILES.mkdir(exist_ok=True)
    grid = Grid(*DOMAIN, step=0.5)
    nucleus = ellipse(grid, CENTRE[0], CENTRE[1], NUCLEUS_RADIUS, NUCLEUS_RADIUS)
    candidates = hex_points(grid, SPACING)
    tumor = inside(grid, nucleus, candidates)

    distance = distance_to(grid, nucleus)
    outside = shell(grid, distance, candidates, *IMMUNE_BAND)
    generator = np.random.default_rng(LAYOUT_SEED)
    chosen = generator.permutation(len(outside))[: T_CELLS + MACROPHAGES]
    if len(chosen) < T_CELLS + MACROPHAGES:
        raise RuntimeError(
            f"the band {IMMUNE_BAND} um around a nucleus of {NUCLEUS_RADIUS} um holds only "
            f"{len(outside)} hex sites, fewer than the {T_CELLS + MACROPHAGES} immune cells"
        )
    t_cells = outside[chosen[:T_CELLS]]
    macrophages = outside[chosen[T_CELLS:]]

    layout = stack(
        {"tumor": tumor, "t_cell": t_cells, "macrophage": macrophages}
    )
    lines = [HEADER]
    for (x, y), label in zip(layout.positions, layout.labels, strict=True):
        lines.append(f"{x:.6f},{y:.6f},0.0,{label}")
    # No trailing newline, the same shape as the file this model is derived from, so the declared
    # row count and `wc -l` disagree by one in the same way and the gate's own off-by-one does not
    # reappear.
    (FILES / "cells.csv").write_text("\n".join(lines))
    (FILES / "cell_rules.csv").write_text("\n".join(RULES) + "\n")

    if arguments.engine and (arguments.engine / "config" / "PhysiCell_settings.xml").is_file():
        shutil.copy2(
            arguments.engine / "config" / "PhysiCell_settings.xml", FILES / "PhysiCell_settings.xml"
        )
        print(f"settings copied from {arguments.engine}/config/PhysiCell_settings.xml")
    else:
        print("settings NOT copied: pass --engine or set PHYSICELL_ROOT", file=sys.stderr)

    counts = layout.counts()
    for label, points in layout.groups().items():
        centre = points.mean(axis=0)
        spread = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
        print(
            f"{label:>11} n={counts[label]:4d} centre=({centre[0]:.2f},{centre[1]:.2f}) "
            f"Rmax={spread.max():.2f} Rg={math.sqrt(float((spread**2).mean())):.2f}"
        )
    print(f"      total {len(layout.labels)} cells, {len(RULES)} rules")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
