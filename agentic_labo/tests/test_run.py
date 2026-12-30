"""The run directory, end to end, against a stand-in engine that mirrors the rule loader.

The stand-in is not a mock that returns a canned string. It reads the settings XML it is given,
resolves the ruleset path **relative to its working directory** and prints one `Adding rule for`
line per accepted row — the same logic as `parse_csv_rules_v3`. That is what lets the real failure
be reproduced here: run it from the wrong directory and it loads zero rules, finishes, and reports
a plausible simulation. Gate A is then shown refusing that run, with no C++ toolchain involved.

The settings XML below puts `<cell_rules>` **after** `<save>`, unlike the stock file where it
happens to come first. A `<folder>` rewrite that is not scoped to the block passes against the
stock file and redirects the output directory against this one.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from agentic_labo.backend.batch import RunSpec
from agentic_labo.backend.gates import GateFailure, RulesNotLoadedError, check_rules_loaded
from agentic_labo.backend.model import ModelDeclaration
from agentic_labo.backend.run import (
    EngineNotBuiltError,
    RunDirectoryError,
    RunFailedError,
    prepare_run_directory,
    run_once,
)
from agentic_labo.config import Engine
from agentic_labo.tests.test_gates import RULES_CSV

SETTINGS_XML = """\
<PhysiCell_settings version="devel-version">
    <parallel>
        <omp_num_threads>1</omp_num_threads>
    </parallel>
    <save>
        <folder>output/</folder>
    </save>
    <cell_rules>
        <rulesets>
            <ruleset protocol="CBHG" version="3.0" format="csv" enabled="true">
                <folder>./config</folder>
                <filename>cell_rules.csv</filename>
            </ruleset>
        </rulesets>
    </cell_rules>
    <initial_conditions>
        <cell_positions type="csv" enabled="true">
            <folder>/somewhere/else</folder>
            <filename>cells.csv</filename>
        </cell_positions>
    </initial_conditions>
</PhysiCell_settings>
"""

STAND_IN = '''\
"""A stand-in for ./project: mirrors core/PhysiCell_rules.cpp's rule loader, nothing else."""
import os, re, sys

print("OMP_NUM_THREADS=" + os.environ.get("OMP_NUM_THREADS", "unset"))
print("cwd=" + os.getcwd())
if os.environ.get("STAND_IN_HANG"):
    import time; time.sleep(float(os.environ["STAND_IN_HANG"]))

xml = open(sys.argv[1]).read()


def block(text, tag):
    opening = text.find("<" + tag + ">")
    if opening < 0:
        return ""
    start = opening + len(tag) + 2
    end = text.find("</" + tag + ">", start)
    return text[start:end] if end >= 0 else ""


def fields_of(line):
    parts = line.split(",")
    return parts if len(parts) == 8 else line.split("\\t")


rules = block(xml, "cell_rules")
if not rules:
    print("Cannot parse cell rules, so disabling.")
else:
    folder = re.search(r"<folder>(.*?)</folder>", rules, re.S).group(1).strip()
    name = re.search(r"<filename>(.*?)</filename>", rules, re.S).group(1).strip()
    path = os.path.join(folder, name)
    if 'enabled="true"' not in rules:
        pass                                   # a disabled ruleset prints nothing at all
    else:
        try:
            text = open(path).read()
        except OSError:
            print("Warning: Rules file " + path + " failed to open.")
        else:
            print("Processing rules in file " + path + " ... ")
            for line in text.split("\\n"):
                if len(line) == 0:
                    continue
                parts = fields_of(line)
                if parts[0][:2] == "//":
                    print("Skipping commented rule (" + line + ")")
                elif len(parts) != 8 or any(p == "" for p in parts):
                    print("Warning: Misformed rule (likely from an empty rules file). Skipping.")
                else:
                    print("Adding rule for " + parts[0] + " cells:\\n\\t" + line)
print("Total simulation runtime: 0 days, 0 hours, 0 minutes, and 0 seconds")
sys.exit(int(os.environ.get("STAND_IN_EXIT", "0")))
'''


@pytest.fixture
def stand_in(tmp_path: Path) -> Path:
    """An executable that behaves like `./project` for everything gate A reads."""
    binary = tmp_path / "project"
    binary.write_text(f"#!{sys.executable}\n{STAND_IN}")
    binary.chmod(0o755)
    return binary


@pytest.fixture
def inputs(tmp_path: Path) -> tuple[Path, Path]:
    source = tmp_path / "model"
    source.mkdir()
    xml = source / "PhysiCell_settings.xml"
    xml.write_text(SETTINGS_XML)
    csv = source / "cell_rules.csv"
    csv.write_text(RULES_CSV)
    return xml, csv


def fake_engine(root: Path) -> Engine:
    return Engine(root=root, branch="accelerated", commit="c" * 40, dirty=False)


# --------------------------------------------------------------------------------------------
# The directory contract
# --------------------------------------------------------------------------------------------


def test_the_directory_holds_its_own_configuration(tmp_path, inputs):
    xml, csv = inputs
    target = prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)
    assert target == tmp_path / "run0" / "config" / "PhysiCell_settings.xml"
    assert (tmp_path / "run0" / "output").is_dir()
    assert (tmp_path / "run0" / "config" / "cell_rules.csv").read_text() == RULES_CSV


def test_the_ruleset_folder_is_rewritten_and_the_save_folder_is_not(tmp_path, inputs):
    """Scoping matters: an unscoped first-match rewrite would hit `<save><folder>output/`."""
    xml, csv = inputs
    target = prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)
    text = target.read_text()
    assert "<folder>output/</folder>" in text
    assert text.count("<folder>./config</folder>") == 1


def test_initial_conditions_are_left_alone_when_their_file_was_not_copied(tmp_path, inputs):
    """A model may read positions from somewhere deliberate; only a local copy earns a rewrite."""
    xml, csv = inputs
    target = prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)
    assert "<folder>/somewhere/else</folder>" in target.read_text()


def test_initial_conditions_are_rewritten_when_their_file_is_copied_in(tmp_path, inputs):
    xml, csv = inputs
    cells = xml.parent / "cells.csv"
    cells.write_text("x,y,z,type\n0,0,0,tumor\n")
    target = prepare_run_directory(
        tmp_path / "run0", settings_xml=xml, rules_csv=csv, extra_config=(cells,)
    )
    text = target.read_text()
    assert "/somewhere/else" not in text
    assert text.count("<folder>./config</folder>") == 2


def test_an_existing_directory_is_refused(tmp_path, inputs):
    xml, csv = inputs
    prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)
    with pytest.raises(RunDirectoryError, match="already exists"):
        prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)


def test_overwrite_discards_a_previous_run_including_its_output(tmp_path, inputs):
    xml, csv = inputs
    prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv)
    (tmp_path / "run0" / "output" / "final.xml").write_text("stale")
    prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=csv, overwrite=True)
    assert not (tmp_path / "run0" / "output" / "final.xml").exists()


def test_overwrite_refuses_a_directory_this_module_did_not_produce(tmp_path, inputs):
    xml, csv = inputs
    precious = tmp_path / "not_a_run"
    precious.mkdir()
    (precious / "thesis.tex").write_text("years of work")
    with pytest.raises(RunDirectoryError, match="refusing to delete"):
        prepare_run_directory(precious, settings_xml=xml, rules_csv=csv, overwrite=True)
    assert (precious / "thesis.tex").exists()


def test_a_filename_disagreement_is_refused_rather_than_resolved(tmp_path, inputs):
    """Equal names, or the run loads the rules of whichever experiment wrote that file last."""
    xml, _ = inputs
    other = xml.parent / "other_rules.csv"
    other.write_text(RULES_CSV)
    with pytest.raises(RunDirectoryError, match="Equal names"):
        prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=other)


def test_an_xml_with_no_cell_rules_block_is_refused(tmp_path, inputs):
    _, csv = inputs
    bare = csv.parent / "bare.xml"
    bare.write_text("<PhysiCell_settings>\n</PhysiCell_settings>\n")
    with pytest.raises(RunDirectoryError, match="no <cell_rules> block"):
        prepare_run_directory(tmp_path / "run0", settings_xml=bare, rules_csv=csv)


def test_a_missing_input_is_named(tmp_path, inputs):
    xml, _ = inputs
    with pytest.raises(RunDirectoryError, match="rules CSV not found"):
        prepare_run_directory(tmp_path / "run0", settings_xml=xml, rules_csv=tmp_path / "nope.csv")


# --------------------------------------------------------------------------------------------
# The failure the gate exists for, reproduced
# --------------------------------------------------------------------------------------------


def test_the_wrong_working_directory_loads_zero_rules_and_the_gate_catches_it(tmp_path, inputs):
    """No crash, no non-zero exit: one warning, zero rules, a finished run. This is LAW L2.

    Run here without `prepare_run_directory`, which is exactly what makes the rewrite load-bearing
    rather than decorative.
    """
    xml, csv = inputs
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    done = subprocess.run(
        [sys.executable, "-c", STAND_IN, str(xml)],
        cwd=elsewhere,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0
    assert "failed to open" in done.stdout
    assert "Total simulation runtime" in done.stdout  # it finished, and looks like a real run
    with pytest.raises(RulesNotLoadedError, match="working directory"):
        check_rules_loaded(done.stdout, csv.read_text())


# --------------------------------------------------------------------------------------------
# One run, gated
# --------------------------------------------------------------------------------------------


def test_a_run_whose_rules_loaded_passes_and_records_what_it_was(tmp_path, inputs, stand_in):
    xml, csv = inputs
    result = run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        binary=stand_in,
    )
    assert (result.rules_declared, result.rules_added) == (6, 6)
    assert result.gate_a == "gate A ok: 6/6 rules loaded"
    assert result.exit_code == 0

    log = (tmp_path / "run0" / "stdout.log").read_text()
    assert f"cwd={tmp_path / 'run0'}" in log  # the engine ran *in* the run directory
    assert "OMP_NUM_THREADS=1" in log  # one thread per process, never a nested pool

    record = json.loads((tmp_path / "run0" / "run.json").read_text())
    assert record["branch"] == "accelerated"
    assert record["commit"] == "c" * 40
    assert record["threads"] == 1
    assert record["seconds"] >= 0


def test_an_emptied_rules_csv_is_refused_and_the_void_run_is_still_recorded(
    tmp_path, inputs, stand_in
):
    """The critic's first scenario: a configuration whose rules CSV was emptied.

    The record is written before the raise on purpose — a void run that leaves no `run.json` is a
    directory somebody reads next week as though it had passed.
    """
    xml, csv = inputs
    csv.write_text("")
    with pytest.raises(RulesNotLoadedError, match="a gate that passes on zero is a decoration"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=stand_in,
        )
    record = json.loads((tmp_path / "run0" / "run.json").read_text())
    assert record["gate_a"] == "gate A VOID"
    assert "Processing rules in file" in (tmp_path / "run0" / "stdout.log").read_text()


def test_a_row_the_engine_skipped_is_refused_with_the_counts(tmp_path, inputs, stand_in):
    xml, csv = inputs
    csv.write_text(RULES_CSV + "tumor,cytokine,increases,apoptosis\n")
    with pytest.raises(RulesNotLoadedError, match="declares 7 rules and the engine added 6"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=stand_in,
        )


def test_a_nonzero_exit_is_refused_although_every_rule_was_added(
    tmp_path, inputs, stand_in, monkeypatch
):
    """`add_rule` prints its line and *then* exits -1 on an unknown type, signal or behavior."""
    xml, csv = inputs
    monkeypatch.setenv("STAND_IN_EXIT", "255")
    with pytest.raises(RulesNotLoadedError, match="exited 255"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=stand_in,
        )
    assert json.loads((tmp_path / "run0" / "run.json").read_text())["exit_code"] == 255


def test_an_untreated_arm_runs_with_no_rules_and_passes(tmp_path, inputs, stand_in):
    xml, _ = inputs
    xml.write_text(SETTINGS_XML.replace('enabled="true"', 'enabled="false"', 1))
    result = run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=None,
        expect_rules=False,
        binary=stand_in,
    )
    assert result.gate_a == "gate A ok: 0/0 rules loaded"


def test_an_unbuilt_engine_says_a_branch_switch_invalidates_the_build(tmp_path, inputs):
    xml, csv = inputs
    with pytest.raises(EngineNotBuiltError, match="invalidates the build"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=tmp_path / "project",
        )


def test_a_binary_that_is_present_but_not_executable_is_refused(tmp_path, inputs):
    xml, csv = inputs
    binary = tmp_path / "project"
    binary.write_text("#!/bin/sh\n")
    with pytest.raises(EngineNotBuiltError):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=binary,
        )


def test_zero_threads_is_refused(tmp_path, inputs, stand_in):
    xml, csv = inputs
    with pytest.raises(ValueError, match="one thread per process"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            threads=0,
            binary=stand_in,
        )


def test_the_thread_count_reaches_the_engine(tmp_path, inputs, stand_in):
    """Both routes, and the XML is the one that acts.

    `main.cpp:91` calls `omp_set_num_threads(PhysiCell_settings.omp_num_threads)` after loading the
    settings, so the environment variable alone leaves the engine on whatever the XML says while
    the run record claims the number that was asked for.
    """
    xml, csv = inputs
    run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        threads=4,
        binary=stand_in,
    )
    assert "OMP_NUM_THREADS=4" in (tmp_path / "run0" / "stdout.log").read_text()
    written = (tmp_path / "run0" / "config" / xml.name).read_text()
    assert "<omp_num_threads>4</omp_num_threads>" in written
    assert xml.read_text().count("<omp_num_threads>1<") == 1, "the source XML must not be edited"


def test_a_settings_xml_with_no_thread_element_is_refused(tmp_path, inputs, stand_in):
    """Rather than let the engine pick its own default under a record that claims otherwise."""
    xml, csv = inputs
    xml.write_text(xml.read_text().replace("<omp_num_threads>1</omp_num_threads>", ""))

    with pytest.raises(RunDirectoryError, match="no <omp_num_threads>"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            threads=4,
            binary=stand_in,
        )


def test_a_run_that_did_not_finish_is_not_a_short_run(tmp_path, inputs, stand_in, monkeypatch):
    """A timeout leaves readable files in `output/`, which is the trap: they are partial."""
    xml, csv = inputs
    monkeypatch.setenv("STAND_IN_HANG", "30")
    with pytest.raises(RunFailedError, match="A partial run is not a short run"):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            timeout=1.0,
            binary=stand_in,
        )
    assert (tmp_path / "run0" / "stdout.log").is_file()


def test_the_engine_is_launched_with_a_path_relative_to_the_run_directory(
    tmp_path, inputs, stand_in
):
    """Absolute paths in argv would work here and hide the cwd defect everywhere else."""
    xml, csv = inputs
    result = run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        binary=stand_in,
    )
    assert result.argv[1] == os.path.join("config", "PhysiCell_settings.xml")


# --------------------------------------------------------------------------------------------
# Gate D in the run path: which model, and how many episodes it wrote
# --------------------------------------------------------------------------------------------


def declaration_for(episodes: int) -> ModelDeclaration:
    """A declaration whose only load-bearing field here is the episode count."""
    return ModelDeclaration(
        name="stand-in",
        engine="physicell",
        engine_version="1.14.2",
        episodes_per_call=episodes,
        files_root="engine:config",
        settings="PhysiCell_settings.xml",
        rules="cell_rules.csv",
        cells="cells.csv",
        cell_types=("tumor",),
        substrates=("oxygen",),
        rule_count=6,
        cell_rows=1,
        owned=False,
        digests={},
    )


def test_a_run_with_no_model_records_that_gate_d_was_not_asked_for(tmp_path, inputs, stand_in):
    """The default must stay what it was: a study that declares nothing is not told it failed."""
    xml, csv = inputs
    result = run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        binary=stand_in,
    )
    assert result.model is None
    assert result.episodes == -1
    assert result.gate_d == "gate D not requested"


def test_a_run_that_writes_fewer_episodes_than_declared_is_refused_with_the_price(
    tmp_path, inputs, stand_in
):
    """Four declared, one written: three quarters of the budget bought nothing, silently.

    Every episode that did run is correct, so gates A, B and C all pass. This is the only check
    that reads the count the budget was computed from.
    """
    xml, csv = inputs
    refusal = "delivers 0.25 times the episodes the budget was computed from"
    with pytest.raises(GateFailure, match=refusal):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=stand_in,
            model=declaration_for(4),
        )


def test_a_refused_episode_count_still_leaves_a_record_naming_the_model(
    tmp_path, inputs, stand_in
):
    """Gate A passed and gate D did not. The directory must not read as a plain gate A pass."""
    xml, csv = inputs
    with pytest.raises(GateFailure):
        run_once(
            fake_engine(tmp_path),
            directory=tmp_path / "run0",
            settings_xml=xml,
            rules_csv=csv,
            binary=stand_in,
            model=declaration_for(4),
        )
    record = json.loads((tmp_path / "run0" / "run.json").read_text())
    assert record["gate_a"] == "gate A ok: 6/6 rules loaded"
    assert record["gate_d"] == "gate D VOID on stand-in"
    assert record["model"] == "stand-in"


def test_a_passing_run_carries_the_model_name_into_its_own_record(tmp_path, inputs, stand_in):
    """The point of the name: a result read next month says which model produced it."""
    xml, csv = inputs
    result = run_once(
        fake_engine(tmp_path),
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        binary=stand_in,
        model=declaration_for(1),
    )
    assert result.model == "stand-in"
    assert result.episodes == 1
    assert "wrote 1 episode(s) per call, as declared" in result.gate_d
    record = json.loads((tmp_path / "run0" / "run.json").read_text())
    assert record["model"] == "stand-in"


def test_the_declaration_survives_the_trip_to_a_worker_process(tmp_path, inputs):
    """`RunSpec` is pickled into the pool, so a declaration that cannot pickle breaks a batch."""
    import pickle

    xml, csv = inputs
    spec = RunSpec(
        name="r0",
        directory=tmp_path / "run0",
        settings_xml=xml,
        rules_csv=csv,
        model=declaration_for(4),
    )
    revived = pickle.loads(pickle.dumps(spec))
    assert revived.model == spec.model
    assert revived.model.episodes_per_call == 4
