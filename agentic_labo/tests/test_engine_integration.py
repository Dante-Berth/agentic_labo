"""The three gates against the real engine. Deselected by default; needs `PHYSICELL_ROOT`, built.

Run with:

    PHYSICELL_ROOT=~/Documents/Git/PhysiCell uv run pytest -m integration -q

The unit tests use a stand-in that mirrors `parse_csv_rules_v3`. A stand-in can only be as right
as my reading of the engine's source, so these two tests are what close that gap: the same
configuration, the real binary, once from the wrong working directory and once prepared properly.

Measured 2026-12-29 against PhysiCell 1.14.2 (branch `main`, commit d5a7016a, 1 h of simulated
time, 6.3-7.0 s of wall clock each, seed pinned at 5 by the stock XML):

| Gate | Case | Result |
|---|---|---|
| A | stock config, wrong working directory | exit 0, 0/6 rules, 4 complete episodes written |
| A | prepared directory | 6/6 rules |
| B | one thread against one thread | 164/220 identical, 56 provenance-only, **0 differing** |
| B | one thread against two threads | 70/220 identical, 36 provenance-only, **114 differing** |
| C | no injection | `drug_1` at 0 in all 3969 voxels, 20 frames |
| C | `<initial_condition>` 0.4 | 3969/3969 voxels reached, peak 0.0199 after decay |

The two-thread row is the point of gate B: the same configuration and the same seed, and the run
does not repeat. 113 of those 114 files are real divergence — `final_cells.mat` among them — and
the 114th is the copied settings XML, which differs by the thread count itself.

The wrong-directory run's only evidence was a single warning on **line 223 of 2424**, and it
exited 0. That exit code is the whole argument for a counting gate; a non-zero exit would have
needed no gate at all.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from agentic_labo.backend.gates import (
    DoseDidNotArriveError,
    RepeatNotIdenticalError,
    RulesNotLoadedError,
    check_dose_arrived,
    check_repeat_is_identical,
    check_rules_loaded,
    compare_run_outputs,
    rules_added,
)
from agentic_labo.backend.run import run_once
from agentic_labo.config import (
    PHYSICELL_ROOT,
    EngineNotConfiguredError,
    EngineRootInvalidError,
    engine,
)
from agentic_labo.results import (
    AmbiguousLabelError,
    cell_frames,
    cell_labels,
    cell_type_names,
    frame_xml_for,
    microenvironment_frames,
    read_cells,
    read_microenvironment,
    substrate_names,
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


def stock_config(root: Path, into: Path, *, drug_initial: str | None = None) -> tuple[Path, ...]:
    """Copy the engine's own configuration, with `max_time` cut so a run finishes in seconds.

    `drug_initial` raises `drug_1`'s initial condition, which is the only way to put the substrate
    into the field without a control loop: its diffusion coefficient is 0 and its Dirichlet
    condition is disabled, so nothing enters at the wall and nothing moves once inside.
    """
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
    if drug_initial is not None:
        text = _set_drug_initial_condition(text, drug_initial)
    xml.write_text(text)
    rules = into / "cell_rules.csv"
    rules.write_text((source / "cell_rules.csv").read_text())
    cells = into / "cells.csv"
    cells.write_text((source / "cells.csv").read_text())
    return xml, rules, cells


def _set_drug_initial_condition(text: str, value: str) -> str:
    """Rewrite `drug_1`'s initial condition, and only that one.

    Every substrate declares an `<initial_condition>` with the same element name, so the edit is
    scoped to the block between `name="drug_1"` and the next `</variable>`. A first-match rewrite
    would have set `anti_tumoral_factor` instead and the test would still have passed, on a
    substrate nobody was dosing.
    """
    start = text.index('name="drug_1"')
    end = text.index("</variable>", start)
    block, substituted = re.subn(
        r'(<initial_condition units="dimensionless">)[^<]*(</initial_condition>)',
        rf"\g<1>{value}\g<2>",
        text[start:end],
    )
    assert substituted == 1, "drug_1 declares no <initial_condition>"
    return text[:start] + block + text[end:]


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


def test_gate_b_passes_on_a_repeat_at_one_thread(tmp_path):
    """Two runs of the same configuration and seed, and 56 of the 220 files still differ.

    That is why the gate canonicalises: the differences are `<current_runtime>`, `<created>`,
    `<last_modified>` and the SVG's wall-clock footer. Reported apart from the identical ones, so a
    canonicalisation that quietly widened would be visible as the provenance count rising.
    """
    found = built_engine()
    xml, rules, cells = stock_config(found.root, tmp_path / "inputs")

    for name in ("first", "second"):
        run_once(
            found,
            directory=tmp_path / name,
            settings_xml=xml,
            rules_csv=rules,
            extra_config=(cells,),
            threads=1,
            timeout=1800,
        )

    report = check_repeat_is_identical(
        tmp_path / "first" / "output", tmp_path / "second" / "output"
    )
    assert report.compared > 100, "a repeat compared on a handful of files proves little"
    assert report.provenance_only, "if nothing differs at all, this gate is not being exercised"
    assert report.differing == ()
    assert all(name.endswith((".xml", ".svg")) for name in report.provenance_only)


def test_gate_b_refuses_the_same_seed_at_two_threads(tmp_path):
    """The failure the gate exists for, measured rather than assumed.

    One thread against two, same configuration, same seed: 114 of 220 files differ, `.mat` files
    among them. The thread count is not a performance setting here, it is part of the result, and
    this is the case that proves a result cannot be read across a change of it.
    """
    found = built_engine()
    xml, rules, cells = stock_config(found.root, tmp_path / "inputs")

    for name, threads in (("one", 1), ("two", 2)):
        run_once(
            found,
            directory=tmp_path / name,
            settings_xml=xml,
            rules_csv=rules,
            extra_config=(cells,),
            threads=threads,
            timeout=1800,
        )

    report = compare_run_outputs(tmp_path / "one" / "output", tmp_path / "two" / "output")
    assert report.differing, "two threads were expected to break the repeat"
    assert any(name.endswith(".mat") for name in report.differing), (
        "only the provenance differed, so the divergence is not in the model output and this "
        "test is no longer measuring what it says"
    )
    with pytest.raises(RepeatNotIdenticalError, match="thread count"):
        check_repeat_is_identical(tmp_path / "one" / "output", tmp_path / "two" / "output")


def test_gate_c_refuses_a_run_with_no_injection_and_passes_once_the_drug_is_there(tmp_path):
    """Both halves of gate C on the real field, in one pair of runs.

    The refusing half needs no sabotage: `drug_1` has `diffusion_coefficient = 0` and no Dirichlet
    condition, so the bare engine writes it as zero in every voxel of every frame however much dose
    a controller believes it commanded. The passing half raises the initial condition to 0.4, which
    is the only route in without a control loop.
    """
    found = built_engine()
    dry_xml, rules, cells = stock_config(found.root, tmp_path / "dry_inputs")
    wet_xml, _, _ = stock_config(found.root, tmp_path / "wet_inputs", drug_initial="0.4")

    names = substrate_names(dry_xml.read_text())
    assert "drug_1" in names

    dry = run_once(
        found,
        directory=tmp_path / "dry",
        settings_xml=dry_xml,
        rules_csv=rules,
        extra_config=(cells,),
        timeout=1800,
    )
    frames = microenvironment_frames(dry.path / "output")
    assert len(frames) > 1, "gate C has to be readable on more than one frame"
    values = read_microenvironment(frames[-1], names=names).of("drug_1")
    assert float(values.max()) == 0.0

    with pytest.raises(DoseDidNotArriveError) as refused:
        check_dose_arrived(values, substrate="drug_1")
    assert "never reached the field" in str(refused.value)
    assert check_dose_arrived(values, substrate="drug_1", expect_dose=False).ok

    wet = run_once(
        found,
        directory=tmp_path / "wet",
        settings_xml=wet_xml,
        rules_csv=rules,
        extra_config=(cells,),
        timeout=1800,
    )
    frame = read_microenvironment(microenvironment_frames(wet.path / "output")[-1], names=names)
    dosed = frame.of("drug_1")
    report = check_dose_arrived(dosed, substrate="drug_1")
    assert report.reached == frame.voxels, "D = 0 and a uniform initial condition stays uniform"
    assert 0.0 < report.peak < 0.4, "the drug decays at 5e-2, so the last frame is below the start"


def test_the_cell_reader_against_a_real_frame(tmp_path):
    """Labels come from the frame's own XML, and the count has to agree with the matrix.

    Measured on this configuration: 76 labels summing to 133 rows, contiguous from 0, and
    `elapsed_time_in_phase` twice (index 8, the cycle phase; index 25, the death model). In the
    frame read here the two columns held equal values, so a silent wrong pick would have been
    invisible in the numbers. That is why `of()` refuses the name instead of taking the first.
    """
    found = built_engine()
    settings_xml, rules, cells_csv = stock_config(found.root, tmp_path / "inputs")

    run = run_once(
        found,
        directory=tmp_path / "cells_run",
        settings_xml=settings_xml,
        rules_csv=rules,
        extra_config=(cells_csv,),
        timeout=1800,
    )

    frames = cell_frames(run.path / "output")
    assert len(frames) > 1, "a spatial summary needs more than one frame"

    types = cell_type_names(settings_xml.read_text())
    assert set(types.values()) == {"tumor", "t_cell", "macrophage"}

    labels = cell_labels(frame_xml_for(frames[-1]).read_text())
    assert sum(label.size for label in labels) == 133
    assert len(labels) == 76

    frame = read_cells(frames[-1], types=types)
    assert frame.matrix.shape == (133, frame.cells)
    assert sum(frame.count_by_type().values()) == frame.cells
    assert frame.position.shape == (3, frame.cells)

    with pytest.raises(AmbiguousLabelError) as refused:
        frame.of("elapsed_time_in_phase")
    assert "8" in str(refused.value) and "25" in str(refused.value)
    assert frame.of("elapsed_time_in_phase", occurrence=0).shape == (frame.cells,)
