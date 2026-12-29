"""The cell reader: refusals first, then what it returns.

The label fragment keeps the real shape of the problem rather than a convenient one: a scalar, a
three-component label, a name that occurs twice, and a scalar sitting *after* the multi-component
one so that a reader slicing by declaration order rather than by index gets it wrong.
"""

from __future__ import annotations

import numpy as np
import pytest
import scipy.io

from agentic_labo.results import (
    AmbiguousLabelError,
    OutputUnreadableError,
    UnknownLabelError,
    cell_frames,
    cell_labels,
    cell_type_names,
    frame_xml_for,
    read_cells,
)

LABELS = """<cellular_information>
<labels>
<label index="0" size="1" units="none">ID</label>
<label index="1" size="3" units="microns">position</label>
<label index="4" size="1" units="none">elapsed_time_in_phase</label>
<label index="5" size="1" units="none">cell_type</label>
<label index="6" size="1" units="none">elapsed_time_in_phase</label>
<label index="7" size="1" units="none">dead</label>
</labels>
</cellular_information>
"""

DEFINITIONS = """<cell_definitions>
        <cell_definition name="tumor" ID="0">
        </cell_definition>
        <cell_definition name="t_cell" ID="1">
        </cell_definition>
        <cell_definition name="macrophage" ID="2">
        </cell_definition>
</cell_definitions>
"""

TYPES = {0: "tumor", 1: "t_cell", 2: "macrophage"}

# ID, x, y, z, phase time (cycle), cell_type, phase time (death), dead
MATRIX = np.array(
    [
        [0.0, 1.0, 2.0, 3.0],
        [-5.0, 0.0, 5.0, 20.0],
        [0.0, 0.0, 0.0, 20.0],
        [0.0, 0.0, 0.0, 0.0],
        [10.0, 11.0, 12.0, 13.0],
        [0.0, 0.0, 1.0, 2.0],
        [90.0, 91.0, 92.0, 93.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
)


def write_frame(
    directory, *, matrix: np.ndarray = MATRIX, labels: str = LABELS, stem="output00000000"
):
    """A `*_cells.mat` and the XML beside it, as PhysiCell writes the pair."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{stem}_cells.mat"
    scipy.io.savemat(str(path), {"cells": matrix})
    (directory / f"{stem}.xml").write_text(f"<MultiCellDS>\n{labels}</MultiCellDS>\n")
    return path


# ------------------------------------------------------------------------------- refusals first


def test_labels_refuse_an_xml_with_no_label_block():
    with pytest.raises(OutputUnreadableError, match="no <label"):
        cell_labels("<MultiCellDS><cellular_information/></MultiCellDS>")


def test_labels_refuse_a_gap_in_the_indices():
    """The index is the row offset. A gap shifts every label after it and returns the wrong
    quantity under the right name — which is exactly what cannot be noticed downstream."""
    broken = LABELS.replace('index="5"', 'index="6"')
    with pytest.raises(OutputUnreadableError, match="index 6 where the labels before it end at 5"):
        cell_labels(broken)


def test_labels_refuse_an_overlap():
    broken = LABELS.replace('index="4" size="1"', 'index="3" size="1"')
    with pytest.raises(OutputUnreadableError, match="index 3 where the labels before it end at 4"):
        cell_labels(broken)


def test_read_refuses_a_row_count_that_does_not_match_the_labels(tmp_path):
    """Frame and label block from two different builds. Every row would be read under another
    row's name, and nothing in the numbers would look wrong."""
    path = write_frame(tmp_path, matrix=np.zeros((9, 4)))
    with pytest.raises(OutputUnreadableError, match="9 rows and its labels describe 8"):
        read_cells(path)


def test_read_refuses_a_frame_with_no_xml_beside_it(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    path = tmp_path / "output00000000_cells.mat"
    scipy.io.savemat(str(path), {"cells": MATRIX})
    with pytest.raises(OutputUnreadableError, match="absent, so the rows"):
        read_cells(path)


def test_read_refuses_a_cell_type_the_configuration_does_not_declare(tmp_path):
    matrix = MATRIX.copy()
    matrix[5, 0] = 7.0
    path = write_frame(tmp_path, matrix=matrix)

    with pytest.raises(OutputUnreadableError, match=r"cell_type \[7\]"):
        read_cells(path, types=TYPES)


def test_of_refuses_a_name_carried_twice(tmp_path):
    """Measured on the real frame: `elapsed_time_in_phase` is at index 8 (the cycle phase) and 25
    (the death model), and in that frame the two columns held *equal* values — so a silent wrong
    pick would have been invisible in the numbers. The reader refuses instead of choosing."""
    frame = read_cells(write_frame(tmp_path))

    with pytest.raises(AmbiguousLabelError, match=r"occurs 2 times.*\[4, 6\]"):
        frame.of("elapsed_time_in_phase")


def test_of_refuses_a_name_the_frame_does_not_carry(tmp_path):
    frame = read_cells(write_frame(tmp_path))
    with pytest.raises(UnknownLabelError, match="never as zero"):
        frame.of("damage")


def test_of_type_refuses_without_the_type_names(tmp_path):
    frame = read_cells(write_frame(tmp_path))
    with pytest.raises(UnknownLabelError, match="no cell-type names"):
        frame.of_type("tumor")


def test_of_type_refuses_an_undeclared_name(tmp_path):
    frame = read_cells(write_frame(tmp_path), types=TYPES)
    with pytest.raises(UnknownLabelError, match="not a cell definition"):
        frame.of_type("fibroblast")


def test_type_names_refuse_two_definitions_of_one_identifier():
    with pytest.raises(OutputUnreadableError, match="share ID 1"):
        cell_type_names(DEFINITIONS.replace('name="macrophage" ID="2"', 'name="macrophage" ID="1"'))


def test_type_names_refuse_two_definitions_of_one_name():
    with pytest.raises(OutputUnreadableError, match="share a name"):
        cell_type_names(DEFINITIONS.replace('name="macrophage"', 'name="t_cell"'))


def test_at_refuses_a_row_outside_the_frame(tmp_path):
    frame = read_cells(write_frame(tmp_path))
    with pytest.raises(UnknownLabelError, match="outside"):
        frame.at(8)


def test_frame_xml_for_refuses_a_file_that_is_not_a_cell_frame(tmp_path):
    with pytest.raises(OutputUnreadableError, match="not a \\*_cells.mat"):
        frame_xml_for(tmp_path / "output00000000_microenvironment0.mat")


# --------------------------------------------------------------------------------- what it reads


def test_labels_are_read_in_row_order():
    labels = cell_labels(LABELS)
    assert [label.name for label in labels][:3] == ["ID", "position", "elapsed_time_in_phase"]
    assert labels[1].size == 3
    assert list(labels[1].rows) == [1, 2, 3]
    assert labels[1].units == "microns"


def test_a_scalar_after_a_multi_component_label_is_not_read_one_row_off(tmp_path):
    """`cell_type` is declared fourth and sits at row 5, because `position` is three rows wide.
    A reader slicing by declaration order would return the cycle phase as the cell type."""
    frame = read_cells(write_frame(tmp_path), types=TYPES)
    assert frame.type_ids.tolist() == [0, 0, 1, 2]
    assert frame.of("cell_type").tolist() == [0.0, 0.0, 1.0, 2.0]


def test_position_is_three_rows_and_the_axes_are_separable(tmp_path):
    frame = read_cells(write_frame(tmp_path))
    assert frame.position.shape == (3, 4)
    assert frame.x.tolist() == [-5.0, 0.0, 5.0, 20.0]
    assert frame.z.tolist() == [0.0, 0.0, 0.0, 0.0]
    assert frame.cells == 4


def test_the_two_occurrences_are_both_reachable(tmp_path):
    frame = read_cells(write_frame(tmp_path))
    assert frame.of("elapsed_time_in_phase", occurrence=0).tolist() == [10.0, 11.0, 12.0, 13.0]
    assert frame.of("elapsed_time_in_phase", occurrence=1).tolist() == [90.0, 91.0, 92.0, 93.0]
    assert [label.index for label in frame.occurrences("elapsed_time_in_phase")] == [4, 6]


def test_count_by_type_keeps_a_type_at_zero(tmp_path):
    """An extinct type is usually the result, and a count built from the column values alone drops
    it. Here no cell is a macrophage once the fourth column is removed."""
    frame = read_cells(write_frame(tmp_path, matrix=MATRIX[:, :3]), types=TYPES)
    assert frame.count_by_type() == {"tumor": 2, "t_cell": 1, "macrophage": 0}


def test_of_type_selects_by_declared_name(tmp_path):
    frame = read_cells(write_frame(tmp_path), types=TYPES)
    assert frame.of_type("tumor").tolist() == [True, True, False, False]
    assert frame.x[frame.of_type("macrophage")].tolist() == [20.0]


def test_labels_may_be_passed_once_for_a_whole_run(tmp_path):
    """Re-parsing the XML per frame is waste when a run has hundreds of saves; the row count is
    still checked against the labels that were passed."""
    path = write_frame(tmp_path)
    labels = cell_labels(LABELS)
    frame = read_cells(path, labels=labels, types=TYPES)
    assert frame.cells == 4

    with pytest.raises(OutputUnreadableError, match="labels describe 8"):
        read_cells(write_frame(tmp_path / "other", matrix=np.zeros((5, 4))), labels=labels)


def test_frames_exclude_initial_and_final(tmp_path):
    for stem in ("output00000000", "output00000001", "initial", "final"):
        write_frame(tmp_path, stem=stem)

    assert [path.name for path in cell_frames(tmp_path)] == [
        "output00000000_cells.mat",
        "output00000001_cells.mat",
    ]


def test_frame_xml_for_names_the_sidecar(tmp_path):
    assert frame_xml_for(tmp_path / "output00000007_cells.mat").name == "output00000007.xml"
