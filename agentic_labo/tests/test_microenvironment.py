"""The microenvironment reader: refusals first, then what it returns.

The XML fragment is copied from `PhysiCell/config/PhysiCell_settings.xml` lines 67-131, attribute
order included — `ID` comes after `units`, which a regex requiring it right after `name` would
miss. The matrices are written with the same tool PhysiCell's output is read by, so the shape
contract is tested rather than described.
"""

from __future__ import annotations

import numpy as np
import pytest
import scipy.io

from agentic_labo.results import (
    OutputUnreadableError,
    UnknownSubstrateError,
    microenvironment_frames,
    read_microenvironment,
    substrate_names,
)

VARIABLES = """<microenvironment_setup>
        <variable name="anti_tumoral_factor" units="dimensionless" ID="0">
        </variable>
        <variable name="pro_tumoral_factor" units="dimensionless" ID="1">
        </variable>
        <variable name="drug_1" units="dimensionless" ID="2">
        </variable>
</microenvironment_setup>
"""

NAMES = ("anti_tumoral_factor", "pro_tumoral_factor", "drug_1")


def write_frame(path, *, substrates: np.ndarray, voxels: int = 4) -> None:
    """A (4 + n, voxels) matrix under the name PhysiCell uses."""
    header = np.vstack(
        [
            np.arange(voxels, dtype=float) + 0.5,
            np.zeros(voxels),
            np.zeros(voxels),
            np.ones(voxels),
        ]
    )
    scipy.io.savemat(
        str(path), {"multiscale_microenvironment": np.vstack([header, substrates])}
    )


# ------------------------------------------------------------------------------- refusals first


def test_substrate_names_refuses_an_xml_with_no_variable():
    with pytest.raises(OutputUnreadableError, match="no <variable"):
        substrate_names("<microenvironment_setup></microenvironment_setup>")


def test_substrate_names_refuses_out_of_order_identifiers():
    """Row 4 + ID is how a substrate is located, so a gap or a reordering cannot be guessed
    around: it would return a different substrate under the name asked for."""
    xml = VARIABLES.replace('ID="1"', 'ID="7"')
    with pytest.raises(OutputUnreadableError, match=r"\[0, 7, 2\]"):
        substrate_names(xml)


def test_substrate_names_refuses_two_substrates_of_one_name():
    xml = VARIABLES.replace('name="drug_1"', 'name="pro_tumoral_factor"')
    with pytest.raises(OutputUnreadableError, match="share a name"):
        substrate_names(xml)


def test_read_refuses_a_missing_file(tmp_path):
    with pytest.raises(OutputUnreadableError, match="does not exist"):
        read_microenvironment(tmp_path / "nothing.mat", names=NAMES)


def test_read_refuses_a_row_count_that_does_not_match_the_xml(tmp_path):
    """The failure this check exists for: output and configuration from two different runs. Row
    4 + ID would then return another substrate under the name asked for, with no error."""
    path = tmp_path / "output00000000_microenvironment0.mat"
    write_frame(path, substrates=np.zeros((5, 4)))

    with pytest.raises(OutputUnreadableError, match="9 rows and the settings XML declares 3"):
        read_microenvironment(path, names=NAMES)


def test_read_refuses_a_file_holding_more_than_one_matrix(tmp_path):
    path = tmp_path / "output00000000_microenvironment0.mat"
    scipy.io.savemat(str(path), {"a": np.zeros((7, 4)), "b": np.zeros((7, 4))})

    with pytest.raises(OutputUnreadableError, match="one matrix was expected"):
        read_microenvironment(path, names=NAMES)


def test_of_refuses_a_substrate_the_run_does_not_declare(tmp_path):
    """A substrate renamed in the XML and not in the analysis must read as absent, never as zero:
    zero is exactly what gate C refuses a run for."""
    path = tmp_path / "output00000000_microenvironment0.mat"
    write_frame(path, substrates=np.zeros((3, 4)))
    frame = read_microenvironment(path, names=NAMES)

    with pytest.raises(UnknownSubstrateError, match="drug_2"):
        frame.of("drug_2")


# --------------------------------------------------------------------------------- what it reads


def test_substrate_names_reads_the_real_attribute_order():
    assert substrate_names(VARIABLES) == NAMES


def test_read_names_the_rows_by_identifier(tmp_path):
    path = tmp_path / "output00000000_microenvironment0.mat"
    substrates = np.array([[0.0] * 4, [1.0] * 4, [0.0, 0.0, 0.25, 0.0]])
    write_frame(path, substrates=substrates)

    frame = read_microenvironment(path, names=NAMES)
    assert frame.voxels == 4
    assert frame.of("drug_1").tolist() == [0.0, 0.0, 0.25, 0.0]
    assert frame.of("pro_tumoral_factor").tolist() == [1.0] * 4
    assert frame.volume.tolist() == [1.0] * 4


def test_within_is_taken_around_a_given_centre(tmp_path):
    """The mesh measured here runs from 0.5 to 62.5 µm, so it is not centred on the origin and the
    centre cannot be left implicit."""
    path = tmp_path / "output00000000_microenvironment0.mat"
    write_frame(path, substrates=np.zeros((3, 4)))
    frame = read_microenvironment(path, names=NAMES)

    assert frame.mesh_centre == (2.0, 0.0)
    assert frame.within(1.0, centre=frame.mesh_centre).tolist() == [False, True, True, False]
    assert frame.within(1.0).tolist() == [True, False, False, False]


def test_frames_exclude_initial_and_final(tmp_path):
    """`initial_` and `final_` duplicate the first and last save. Counting them would make "the
    dose was never non-zero" rest on the same frame twice."""
    for name in (
        "output00000000_microenvironment0.mat",
        "output00000001_microenvironment0.mat",
        "initial_microenvironment0.mat",
        "final_microenvironment0.mat",
    ):
        write_frame(tmp_path / name, substrates=np.zeros((3, 4)))

    found = [path.name for path in microenvironment_frames(tmp_path)]
    assert found == [
        "output00000000_microenvironment0.mat",
        "output00000001_microenvironment0.mat",
    ]


def test_frames_recurse_into_episode_directories(tmp_path):
    for episode in ("episode00000000", "episode00000001"):
        (tmp_path / episode).mkdir()
        write_frame(
            tmp_path / episode / "output00000000_microenvironment0.mat",
            substrates=np.zeros((3, 4)),
        )

    assert len(microenvironment_frames(tmp_path)) == 2
