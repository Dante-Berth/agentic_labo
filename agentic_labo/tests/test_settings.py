"""Editing one number in a settings XML, and refusing every target that is not exactly one.

The fixture below is deliberately hostile in the three ways the stock file is: two cell types carry
the same element names, the cycle has several `<rate>` elements, and `full_data` and `SVG` both
hold an `<interval>`. Each of those is a chance to write the wrong number and see nothing.
"""

from __future__ import annotations

import pytest

from agentic_labo.backend.settings import (
    SettingAmbiguousError,
    SettingNotFoundError,
    block_of,
    cell_definition_of,
    enable_save,
    set_cell_parameter,
    set_cells_file,
    set_max_time,
    set_number,
    set_save_interval,
    set_secretion_rate,
    set_seed,
    set_user_parameter,
)

XML = """\
<PhysiCell_settings version="devel-version">
    <!-- a comment the engine ignores and a rewrite must keep -->
    <overall>
        <max_time units="min">10080</max_time>
        <dt_diffusion units="min">0.01</dt_diffusion>
    </overall>
    <save>
        <folder>output/</folder>
        <full_data>
            <interval units="min">15</interval>
            <enable>true</enable>
        </full_data>
        <SVG>
            <interval units="min">15</interval>
            <enable>true</enable>
        </SVG>
    </save>
    <options>
        <random_seed>5</random_seed>
    </options>
    <cell_definitions>
        <cell_definition name="tumor" ID="0">
            <phenotype>
                <cycle code="5" name="live">
                    <phase_transition_rates units="1/min">
                        <rate start_index="0" end_index="0" fixed_duration="false">3e-4</rate>
                    </phase_transition_rates>
                </cycle>
                <mechanics>
          <cell_cell_adhesion_strength units="micron/min">0.4</cell_cell_adhesion_strength>
                </mechanics>
            </phenotype>
        </cell_definition>
        <cell_definition name="t_cell" ID="1">
            <phenotype>
                <cycle code="6" name="Ki67">
                    <phase_transition_rates units="1/min">
                        <rate start_index="0" end_index="1" fixed_duration="false">1e-3</rate>
                        <rate start_index="1" end_index="0" fixed_duration="true">2e-3</rate>
                    </phase_transition_rates>
                </cycle>
                <mechanics>
          <cell_cell_adhesion_strength units="micron/min">0.9</cell_cell_adhesion_strength>
                </mechanics>
            </phenotype>
        </cell_definition>
    </cell_definitions>
    <initial_conditions>
        <cell_positions type="csv" enabled="true">
            <folder>./config</folder>
            <filename>cells.csv</filename>
        </cell_positions>
    </initial_conditions>
    <user_parameters>
        <growth_rate type="double" units="0" description="">2.99e-4</growth_rate>
        <drug_1_dose type="double" units="" description="">0</drug_1_dose>
    </user_parameters>
</PhysiCell_settings>
"""


def value_of(text: str, element: str) -> list[str]:
    import re

    return re.findall(rf"<{element}\b[^>]*>([^<]*)</{element}>", text)


# --------------------------------------------------------------------------------------------
# What it refuses
# --------------------------------------------------------------------------------------------


def test_a_missing_element_is_not_a_silent_no_op():
    with pytest.raises(SettingNotFoundError) as refused:
        set_number(XML, "diffusion_coefficient", 300.0)
    assert "diffusion_coefficient" in str(refused.value)


def test_a_missing_block_is_not_an_empty_block():
    with pytest.raises(SettingNotFoundError):
        block_of(XML, "microenvironment_setup")


def test_an_unknown_cell_type_lists_the_ones_that_exist():
    with pytest.raises(SettingNotFoundError) as refused:
        cell_definition_of(XML, "macrophage")
    assert "tumor" in str(refused.value) and "t_cell" in str(refused.value)


def test_a_duplicated_cell_definition_is_refused():
    doubled = XML.replace('name="t_cell" ID="1"', 'name="tumor" ID="1"')
    with pytest.raises(SettingAmbiguousError) as refused:
        cell_definition_of(doubled, "tumor")
    assert "loads the last one" in str(refused.value)


def test_an_element_that_repeats_in_the_scope_is_refused_with_its_values():
    with pytest.raises(SettingAmbiguousError) as refused:
        set_cell_parameter(XML, cell_type="t_cell", element="rate", value=5e-3)
    assert "occurs 2 times" in str(refused.value)
    assert "1e-3" in str(refused.value) and "2e-3" in str(refused.value)


def test_an_interval_outside_a_section_is_refused_because_two_sections_hold_one():
    with pytest.raises(SettingAmbiguousError) as refused:
        set_number(XML, "interval", 180.0)
    assert "occurs 2 times" in str(refused.value)


def test_an_occurrence_past_the_end_is_refused():
    with pytest.raises(SettingNotFoundError):
        set_cell_parameter(XML, cell_type="t_cell", element="rate", value=5e-3, occurrence=2)


# --------------------------------------------------------------------------------------------
# What it writes
# --------------------------------------------------------------------------------------------


def test_one_cycle_rate_is_written_and_the_other_cell_type_is_untouched():
    written = set_cell_parameter(XML, cell_type="tumor", element="rate", value=3e-3)
    assert value_of(written, "rate") == ["0.003", "1e-3", "2e-3"]


def test_the_named_occurrence_is_the_one_written():
    written = set_cell_parameter(XML, cell_type="t_cell", element="rate", value=5e-3, occurrence=1)
    assert value_of(written, "rate") == ["3e-4", "1e-3", "0.005"]


def test_adhesion_is_scoped_to_its_cell_type():
    written = set_cell_parameter(
        XML, cell_type="tumor", element="cell_cell_adhesion_strength", value=2.0
    )
    assert value_of(written, "cell_cell_adhesion_strength") == ["2.0", "0.9"]


def test_the_attributes_and_the_comment_survive_the_edit():
    written = set_cell_parameter(XML, cell_type="tumor", element="rate", value=3e-3)
    assert 'start_index="0" end_index="0" fixed_duration="false"' in written
    assert "a comment the engine ignores" in written
    assert len(written.splitlines()) == len(XML.splitlines())


def test_only_the_targeted_characters_change():
    written = set_cell_parameter(XML, cell_type="tumor", element="rate", value=3e-3)
    differing = [
        (before, after)
        for before, after in zip(XML.splitlines(), written.splitlines(), strict=True)
        if before != after
    ]
    assert len(differing) == 1 and "3e-4" in differing[0][0] and "0.003" in differing[0][1]


def test_the_two_save_sections_are_told_apart():
    written = set_save_interval(XML, 180.0, section="full_data")
    assert value_of(written, "interval") == ["180.0", "15"]
    written = set_save_interval(XML, 720.0, section="SVG")
    assert value_of(written, "interval") == ["15", "720.0"]


def test_svg_can_be_turned_off_without_touching_full_data():
    written = enable_save(XML, False, section="SVG")
    assert value_of(written, "enable") == ["true", "false"]


def test_the_seed_and_the_horizon():
    assert value_of(set_seed(XML, 11), "random_seed") == ["11"]
    assert value_of(set_max_time(XML, 720.0), "max_time") == ["720.0"]


def test_an_integer_is_written_without_a_decimal_point():
    assert value_of(set_seed(XML, 7), "random_seed") == ["7"]


def test_a_user_parameter_is_written_inside_its_block():
    written = set_user_parameter(XML, name="drug_1_dose", value=0.4)
    assert value_of(written, "drug_1_dose") == ["0.4"]


def test_editing_twice_composes():
    once = set_cell_parameter(XML, cell_type="tumor", element="rate", value=3e-3)
    twice = set_cell_parameter(
        once, cell_type="tumor", element="cell_cell_adhesion_strength", value=1.5
    )
    assert value_of(twice, "rate")[0] == "0.003"
    assert value_of(twice, "cell_cell_adhesion_strength") == ["1.5", "0.9"]


# --------------------------------------------------------------------------------------------
# Which initial condition the engine reads
# --------------------------------------------------------------------------------------------


def test_the_arm_s_file_is_named_in_the_settings():
    written = set_cells_file(XML, "cells_excluded.csv")
    assert value_of(written, "filename") == ["cells_excluded.csv"]


def test_naming_the_file_leaves_the_folder_alone():
    """The folder is where the harness puts the run's config; only the file name is the arm."""
    assert value_of(set_cells_file(XML, "cells_desert.csv"), "folder") == ["output/", "./config"]


def test_an_unnamed_initial_condition_is_refused_rather_than_written_empty():
    with pytest.raises(SettingNotFoundError, match="needs a name"):
        set_cells_file(XML, "   ")


def test_only_the_named_element_changes():
    written = set_cells_file(XML, "cells_suppressed.csv")
    assert len(written) - len(XML) == len("cells_suppressed.csv") - len("cells.csv")


# --------------------------------------------------------------------------------------------
# Secretion: one rate per substrate per cell type
# --------------------------------------------------------------------------------------------


def _secreting(cell: str, rates: dict[str, str]) -> str:
    blocks = "".join(
        f'<substrate name="{name}"><secretion_rate units="1/min">{rate}</secretion_rate>'
        "<uptake_rate>0</uptake_rate></substrate>"
        for name, rate in rates.items()
    )
    return f'<cell_definition name="{cell}"><secretion>{blocks}</secretion></cell_definition>'


SECRETING = (
    "<cell_definitions>"
    + _secreting("tumor", {"signal": "0.0", "drug": "0.0"})
    + _secreting("t_cell", {"signal": "0.0", "drug": "5.0"})
    + "</cell_definitions>"
)


def test_a_secretion_rate_is_written_for_its_cell_and_its_substrate_only():
    written = set_secretion_rate(SECRETING, cell_type="tumor", substrate="signal", value=10.0)
    assert value_of(written, "secretion_rate") == ["10.0", "0.0", "0.0", "5.0"]


def test_a_substrate_the_cell_does_not_list_is_refused_with_the_ones_it_lists():
    with pytest.raises(SettingNotFoundError, match="lists no substrate 'oxygen'.*signal"):
        set_secretion_rate(SECRETING, cell_type="tumor", substrate="oxygen", value=1.0)


def test_an_unknown_cell_type_is_refused_for_secretion_too():
    with pytest.raises(SettingNotFoundError, match="no cell definition is named 'b_cell'"):
        set_secretion_rate(SECRETING, cell_type="b_cell", substrate="signal", value=1.0)


def test_a_substrate_listed_twice_is_refused_rather_than_guessed():
    doubled = SECRETING.replace(
        '<substrate name="drug"',
        '<substrate name="signal"><secretion_rate>9</secretion_rate>'
        '</substrate><substrate name="drug"',
        1,
    )
    with pytest.raises(SettingAmbiguousError, match="lists substrate 'signal' 2 times"):
        set_secretion_rate(doubled, cell_type="tumor", substrate="signal", value=1.0)
