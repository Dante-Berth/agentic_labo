"""tme-hot differs from tme-cold in the documented constants and nowhere else; R9's grader refuses.

Both models are files in the repository, so these tests need no engine.
"""

from __future__ import annotations

import difflib
import importlib.util
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
COLD = REPO / "models" / "tme-cold" / "files"
HOT = REPO / "models" / "tme-hot" / "files"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_three_cell_files_of_tme_hot_are_byte_copies_of_tme_cold():
    """A different layout would make a difference between the series a difference of placement."""
    for name in ("cells.csv", "cells_desert.csv", "cells_excluded.csv", "cells_suppressed.csv"):
        assert (HOT / name).read_bytes() == (COLD / name).read_bytes()


def test_the_settings_of_tme_hot_differ_from_tme_cold_in_exactly_the_documented_lines():
    cold = (COLD / "PhysiCell_settings.xml").read_text().splitlines()
    hot = (HOT / "PhysiCell_settings.xml").read_text().splitlines()
    changed = [
        line[1:].strip()
        for line in difflib.unified_diff(cold, hot, lineterm="", n=0)
        if line[:1] in "+-" and line[:3] not in ("+++", "---")
    ]
    assert len(changed) == 12, changed  # six constants, each seen once removed and once added
    assert sum("<speed" in line for line in changed) == 2
    assert sum("attack_rate" in line for line in changed) == 2
    assert sum("attack_duration" in line for line in changed) == 2


def test_the_kill_path_is_on_for_the_t_cell_against_the_tumor_only():
    build = _load(REPO / "models" / "tme-hot" / "build.py", "tme_hot_build")
    text = build.hot_settings((COLD / "PhysiCell_settings.xml").read_text())
    start = text.index('<cell_definition name="t_cell"')
    block = text[start : text.index("</cell_definition>", start)]
    assert '<attack_rate name="tumor" units="1/min">0.004<' in block
    assert '<attack_rate name="t_cell" units="1/min">0.0<' in block
    assert '<attack_rate name="macrophage" units="1/min">0.0<' in block


def test_the_damage_rule_is_loaded_with_the_seven_inherited_rules():
    rules = (HOT / "cell_rules.csv").read_text().splitlines()
    assert len(rules) == 8
    assert rules[:7] == (COLD / "cell_rules.csv").read_text().splitlines()
    assert rules[7].startswith("tumor,damage,increases,apoptosis")


# --------------------------------------------------------------------------------------------
# R9's grader
# --------------------------------------------------------------------------------------------

R9 = _load(REPO / "experiments" / "2027-01-02_hot_kill_path" / "run_hot_kill_path.py", "r9_runner")


def _row(arm: str, on: bool, seed: int, count: float) -> dict:
    return {
        "ok": True,
        "seed": seed,
        "read": {"arm": arm, "attack_on": on, "final": {"tumor_count": count}},
    }


def _rows(on_counts: dict[str, list[float]], off_counts: dict[str, list[float]]) -> list[dict]:
    rows = []
    for arm in R9.ARMS:
        for seed, (a, b) in enumerate(zip(on_counts[arm], off_counts[arm], strict=True)):
            rows += [_row(arm, True, seed, a), _row(arm, False, seed, b)]
    return rows


def test_a_kill_path_that_removes_cells_in_every_arm_is_graded_a_success():
    off = {arm: [300.0, 310.0, 305.0, 295.0, 300.0] for arm in R9.ARMS}
    on = {
        "desert": [270.0, 282.0, 276.0, 265.0, 272.0],
        "excluded": [265.0, 280.0, 270.0, 262.0, 268.0],
        "suppressed": [200.0, 210.0, 205.0, 195.0, 201.0],
    }
    rows = _rows(on, off)
    effects = R9.paired_effects(rows)
    verdict = R9.grade(effects, R9.layout_contrast(rows))
    assert verdict["kill_path"]["success"] and not verdict["kill_path"]["fault"]
    assert verdict["layout"]["success"]


def test_a_kill_path_that_does_nothing_is_a_fault_and_not_a_finding():
    """The deliberately broken input: attack on equals attack off, so nothing was killed."""
    same = {arm: [300.0, 310.0, 305.0, 295.0, 300.0] for arm in R9.ARMS}
    rows = _rows(same, same)
    verdict = R9.grade(R9.paired_effects(rows), R9.layout_contrast(rows))
    assert verdict["kill_path"]["fault"] and not verdict["kill_path"]["success"]
    assert verdict["layout"]["killed"]


def test_the_pairing_follows_the_seed_and_not_the_order_the_rows_came_back_in():
    rows = [
        _row("desert", True, 1, 250.0),
        _row("desert", False, 0, 300.0),
        _row("desert", True, 0, 280.0),
        _row("desert", False, 1, 290.0),
    ]
    effects = R9.paired_effects(rows)["desert"]
    assert sorted(effects["differences"]) == [-40.0, -20.0]


def test_a_missing_seed_leaves_the_study_ungraded():
    off = {arm: [300.0, 310.0, 305.0, 295.0, 300.0] for arm in R9.ARMS}
    on = {arm: [250.0, 250.0, 250.0, 250.0, 250.0] for arm in R9.ARMS}
    rows = [r for r in _rows(on, off) if not (r["seed"] == 4 and r["read"]["attack_on"])]
    verdict = R9.grade(R9.paired_effects(rows), R9.layout_contrast(rows))
    assert not verdict["graded"] and not verdict["kill_path"]["success"]


def test_the_attack_switch_writes_zero_for_the_tumor_target_and_nothing_else(tmp_path: Path):
    stock = HOT / "PhysiCell_settings.xml"
    off = R9.written_settings(stock, tmp_path / "off.xml", np.array([0.0, 1440.0, 0.0]), 7)
    on = R9.written_settings(stock, tmp_path / "on.xml", np.array([0.0, 1440.0, 1.0]), 7)
    read = R9.read_run  # the read-back is what the record trusts, not the switch
    assert read is not None
    lines = [
        line
        for line in difflib.unified_diff(
            on.read_text().splitlines(), off.read_text().splitlines(), lineterm="", n=0
        )
        if line[:1] in "+-" and line[:3] not in ("+++", "---")
    ]
    assert len(lines) == 2 and "0.004" in lines[0] and ">0.0<" in lines[1]
