"""Gate A against the real engine. Deselected by default; needs `PHYSICELL_ROOT` and a build.

Run with:

    PHYSICELL_ROOT=~/Documents/Git/PhysiCell uv run pytest -m integration -q

The unit tests use a stand-in that mirrors `parse_csv_rules_v3`. A stand-in can only be as right
as my reading of the engine's source, so these two tests are what close that gap: the same
configuration, the real binary, once from the wrong working directory and once prepared properly.

Measured 2026-12-29 against PhysiCell 1.14.2 (branch `main`, commit d5a7016a, one OpenMP thread):
the wrong-directory run **exited 0**, wrote four complete episodes to `output/`, and printed its
only evidence as a single warning on **line 223 of 2424**. Gate A refused it on three counts. The
prepared run loaded 6/6 rules in 7.3 s. That exit code is the whole argument for a counting gate —
a non-zero exit would have needed no gate at all.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from agentic_labo.backend.gates import RulesNotLoadedError, check_rules_loaded, rules_added
from agentic_labo.backend.run import run_once
from agentic_labo.config import (
    PHYSICELL_ROOT,
    EngineNotConfiguredError,
    EngineRootInvalidError,
    engine,
)

pytestmark = pytest.mark.integration

SHORT_RUN_MINUTES = "60.0"  # one simulated hour: a few seconds of wall clock


def built_engine():
    try:
        found = engine()
    except (EngineNotConfiguredError, EngineRootInvalidError) as why:
        pytest.skip(f"{PHYSICELL_ROOT}: {why}")
    if not found.is_built:
        pytest.skip(f"{found.project} is not built; run `make` in the engine root")
    return found


def stock_config(root: Path, into: Path) -> tuple[Path, Path, Path]:
    """Copy the engine's own configuration, with `max_time` cut so a run finishes in seconds."""
    into.mkdir(parents=True, exist_ok=True)
    source = root / "config"
    for name in ("PhysiCell_settings.xml", "cell_rules.csv", "cells.csv"):
        if not (source / name).is_file():
            pytest.skip(f"{source / name} is absent; this checkout's config/ is not the stock one")
    xml = into / "PhysiCell_settings.xml"
    text, substituted = re.subn(
        r'(<max_time units="min">)[^<]*(</max_time>)',
        rf"\g<1>{SHORT_RUN_MINUTES}\g<2>",
        (source / "PhysiCell_settings.xml").read_text(),
    )
    assert substituted == 1, "max_time not found in the settings XML"
    xml.write_text(text)
    rules = into / "cell_rules.csv"
    rules.write_text((source / "cell_rules.csv").read_text())
    cells = into / "cells.csv"
    cells.write_text((source / "cells.csv").read_text())
    return xml, rules, cells


def test_the_wrong_working_directory_finishes_with_exit_zero_and_zero_rules(tmp_path):
    """LAW L2, reproduced against the binary rather than described.

    `cells.csv` is copied and `cell_rules.csv` is not, so the rules are the only thing missing and
    the exit code cannot come from anywhere else. With `cells.csv` missing too the engine exits
    255, which would make this look better than the real failure is.
    """
    found = built_engine()
    xml, rules, cells = stock_config(found.root, tmp_path / "inputs")

    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "config").mkdir(parents=True)
    (elsewhere / "config" / xml.name).write_text(xml.read_text())
    (elsewhere / "config" / "cells.csv").write_text(cells.read_text())

    done = subprocess.run(
        [str(found.project), f"config/{xml.name}"],
        cwd=elsewhere,
        capture_output=True,
        text=True,
        env={"OMP_NUM_THREADS": "1", "PATH": "/usr/bin:/bin"},
        timeout=900,
        check=False,
    )

    assert done.returncode == 0, "the premise of this gate is that the run does NOT fail"
    assert rules_added(done.stdout) == 0
    assert "failed to open" in done.stdout
    assert list((elsewhere / "output").glob("*")), "it wrote output, which is what makes it a trap"

    with pytest.raises(RulesNotLoadedError) as refused:
        check_rules_loaded(done.stdout, rules.read_text(), exit_code=done.returncode)
    assert "working directory" in str(refused.value)


def test_a_prepared_run_loads_every_rule_the_csv_declares(tmp_path):
    found = built_engine()
    xml, rules, cells = stock_config(found.root, tmp_path / "inputs")

    result = run_once(
        found,
        directory=tmp_path / "ok",
        settings_xml=xml,
        rules_csv=rules,
        extra_config=(cells,),
        timeout=900,
    )

    assert result.rules_declared > 0
    assert result.rules_added == result.rules_declared
    assert result.exit_code == 0
    assert result.branch == found.branch
    assert list((tmp_path / "ok" / "output").glob("*"))
    assert (tmp_path / "ok" / "run.json").is_file()
