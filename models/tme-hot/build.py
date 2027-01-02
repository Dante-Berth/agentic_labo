# ruff: noqa: E501  (the docstring holds a table; a wrapped row is unreadable)
"""Build tme-hot: tme-cold with sourced T-cell motility and a kill path that can fire.

**Why a new series.** The audit of R6–R8 ([PREREG.md](../../PREREG.md) R8, red-team report of
2027-01-02) found two constants of `tme-cold` that decide every reading made on it: the T cell
moves at 0.1 µm/min (in vivo: 3–10) and no cell kills (`attack_rate` is 0 for every pair, so the
only kill path is a cytokine of 0.55 µm range, smaller than a voxel). A number measured there is
not a number about a tumor that can turn hot, and changing those constants changes every earlier
reading, so the change opens a series ([L7](../../LAWS.md)) instead of editing `tme-cold`.
`tme-cold` stays what it was, R6 and R7 stay its baseline, and nothing here is pooled with them.

**Unchanged, copied byte for byte from `tme-cold`:** the three cell files (so the layouts, the
counts and the geometry are the same), the domain, the voxel and the horizon. **Changed, and only
this:** six constants and one rule, each marked below as sourced or chosen.

| Constant | tme-cold | tme-hot | Status | Where it comes from |
|---|---|---|---|---|
| T-cell speed | 0.1 µm/min | 4 | sourced | CD8 in human/mouse tumors, 3–10 µm/min: Bougherara 2015 (10.3389/fimmu.2015.00500), Mrass 2006 (10.1084/jem.20060710), Boissonnas 2007 (10.1084/jem.20061890) |
| T-cell migration bias | 0.6 | 0 | sourced | measured angle to the tumor edge 53.8 ± 6.5° against 45° for a random walk: Bougherara 2015 |
| T-cell persistence | 1 min | 5 | chosen | no primary value; displacement ∝ √t from ~13 min suggests a few minutes at most |
| `attack_rate` t_cell → tumor | 0 | 4e-3 /min | sourced, with a reserve | Halle 2016 (10.1016/j.immuni.2016.01.010): 6 kills per CTL per day = 4.2e-3 /min. In the engine this is the rate at which an attack *starts* on a touched target, so 4.2 h of contact on average before an attack begins |
| `attack_duration` | 0 | 120 min | chosen from a sourced floor | at least 100–150 min of contact to death, Weigelin 2021 (10.1038/s41467-021-25282-3) |
| `attack_damage_rate` | 0 | 1.0 /min | chosen | only a scale: the rule below sets what a unit of damage means |
| rule `tumor,damage,increases,apoptosis,0.05,60,4,0` | none | added | chosen | converts damage to death: half of the maximum rate after 60 damage units, i.e. 60 min of attack |

**Inherited and still chosen, stated so it is not discovered later:** the cell volumes of 3 µm³
(a real cell is two orders of magnitude larger; the audit names this the decision to take before
the next series, because correcting it changes every length here); the tumor secretion rates; the
macrophage ring as a stand-in for a barrier; the chemokine range (no primary value exists for
CXCL9/10 diffusion). The T cell's advanced chemotaxis is left declared and enabled, inert while
the field is 0, exactly as in `tme-cold`.

Run: `uv run python models/tme-hot/build.py --engine $PHYSICELL_ROOT`. It reads `tme-cold`'s
files and the engine's stock settings, writes the checkout nowhere.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

from agentic_labo.backend.model import DECLARATION, measure, render_declaration
from agentic_labo.backend.settings import cell_definition_of, set_cell_parameter
from agentic_labo.config import Engine

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"
COLD = HERE.parent / "tme-cold" / "files"

PHENOTYPES = ("desert", "excluded", "suppressed")

# sourced or chosen, as in the table of the module docstring
T_CELL_SPEED = 4.0
T_CELL_PERSISTENCE = 5.0
T_CELL_BIAS = 0.0
ATTACK_RATE = 4.0e-3
ATTACK_DURATION = 120.0
ATTACK_DAMAGE_RATE = 1.0
KILL_RULE = "tumor,damage,increases,apoptosis,0.05,60,4,0"


def hot_settings(cold_text: str) -> str:
    """The tme-cold settings with the motility and the attack of the T cell rewritten."""
    text = cold_text
    for element, value in (
        ("speed", T_CELL_SPEED),
        ("persistence_time", T_CELL_PERSISTENCE),
        ("migration_bias", T_CELL_BIAS),
        ("attack_damage_rate", ATTACK_DAMAGE_RATE),
        ("attack_duration", ATTACK_DURATION),
    ):
        text = set_cell_parameter(text, cell_type="t_cell", element=element, value=value)
    # The T cell's attack rates are listed by target in the file's own order: read it, then write
    # the tumor entry by name, so a reordered stock file cannot send the rate to another target.
    start, end = cell_definition_of(text, "t_cell")
    names = [n for n in re.findall(r'<attack_rate name="([^"]+)"', text[start:end])]
    text = set_cell_parameter(
        text,
        cell_type="t_cell",
        element="attack_rate",
        value=ATTACK_RATE,
        occurrence=names.index("tumor"),
    )
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        type=Path,
        default=Path(os.environ["PHYSICELL_ROOT"]) if os.environ.get("PHYSICELL_ROOT") else None,
        help="the PhysiCell checkout, used to measure the declaration; it is read, never written",
    )
    parser.add_argument("--episodes-per-call", type=int, default=4)
    arguments = parser.parse_args()
    if arguments.engine is None:
        print("pass --engine or set PHYSICELL_ROOT", file=sys.stderr)
        return 1

    FILES.mkdir(exist_ok=True)
    for name in ("cells.csv", *(f"cells_{p}.csv" for p in PHENOTYPES)):
        shutil.copyfile(COLD / name, FILES / name)
    rules = (COLD / "cell_rules.csv").read_text().rstrip("\n") + "\n" + KILL_RULE + "\n"
    (FILES / "cell_rules.csv").write_text(rules)
    cold_text = (COLD / "PhysiCell_settings.xml").read_text(encoding="utf-8")
    (FILES / "PhysiCell_settings.xml").write_text(hot_settings(cold_text), encoding="utf-8")

    measured = measure(
        engine=Engine(root=arguments.engine, branch="", commit="", dirty=False),
        settings=FILES / "PhysiCell_settings.xml",
        rules=FILES / "cell_rules.csv",
        cells=FILES / "cells.csv",
        episodes_per_call=arguments.episodes_per_call,
        variants={p: FILES / f"cells_{p}.csv" for p in PHENOTYPES},
    )
    (HERE / DECLARATION).write_text(
        render_declaration(
            HERE.name,
            measured,
            files_root="files",
            settings="PhysiCell_settings.xml",
            rules="cell_rules.csv",
            cells="cells.csv",
            note=(
                "tme-cold with sourced T-cell motility and a kill path; cell files are copies.\n"
                "See models/tme-hot/build.py for each constant and whether it is sourced."
            ),
            generator="`models/tme-hot/build.py`",
        ),
        encoding="utf-8",
    )
    print(f"{len(rules.splitlines())} rules; declaration written to {HERE / DECLARATION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
