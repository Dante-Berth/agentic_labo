"""Gates B and C, each shown refusing before it is shown passing.

The fragments below are not invented. The XML provenance block is copied from line 30 of a real
`output00000001.xml` written by PhysiCell 1.14.2, attribute included, and the two SVG time lines
are lines 16 and 1220 of a real `final.svg`. Those two SVG lines are the whole reason the
canonicalisation is anchored: one of them is simulated time and must survive.
"""

from __future__ import annotations

import numpy as np
import pytest

from agentic_labo.backend.gates import (
    DoseDidNotArriveError,
    RepeatNotIdenticalError,
    canonical_bytes,
    check_dose_arrived,
    check_repeat_is_identical,
    compare_run_outputs,
    read_dose,
)

PROVENANCE = """\t\t<current_runtime units="sec">{runtime}</current_runtime>
\t\t<created>{stamp}</created>
\t\t<last_modified>{stamp}</last_modified>
"""

SVG = """<svg>
   Current time: {simulated} days, 1 hours, and 0.02 minutes, z = 0.00 &#956;m
   0 days, 0 hours, 0 minutes, and {runtime} seconds
</svg>
"""


def output_xml(*, runtime: str, stamp: str, cells: int = 412) -> str:
    """An output XML: a provenance block, then a number that is part of the result."""
    return (
        "<MultiCellDS>\n\t<metadata>\n"
        + PROVENANCE.format(runtime=runtime, stamp=stamp)
        + f"\t</metadata>\n\t<cellular_information>{cells}</cellular_information>\n</MultiCellDS>\n"
    )


def write_run(directory, *, runtime: str, stamp: str, cells: int = 412, simulated: str = "0"):
    """Write one output tree: the three kinds that were measured, plus one that must stay strict."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "output00000001.xml").write_text(
        output_xml(runtime=runtime, stamp=stamp, cells=cells)
    )
    (directory / "output00000001.svg").write_text(SVG.format(runtime=runtime, simulated=simulated))
    (directory / "output00000001_cells.mat").write_bytes(b"\x00\x01" + str(cells).encode())
    return directory


# ------------------------------------------------------------------------------- gate B refusing


def test_gate_b_refuses_two_directories_with_nothing_in_common(tmp_path):
    """A gate that passes on an empty comparison is a decoration. This is the likeliest mistake:
    pointing the comparison one level above or below the directory the engine wrote into."""
    first = tmp_path / "a"
    second = tmp_path / "b"
    first.mkdir()
    second.mkdir()

    with pytest.raises(RepeatNotIdenticalError, match="no file in common"):
        check_repeat_is_identical(first, second)


def test_gate_b_refuses_a_differing_result_number(tmp_path):
    """The case the gate exists for: same provenance shape, different content."""
    write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z", cells=412)
    write_run(tmp_path / "b", runtime="0.7190", stamp="2026-12-29T15:34:41Z", cells=413)

    with pytest.raises(RepeatNotIdenticalError) as raised:
        check_repeat_is_identical(tmp_path / "a", tmp_path / "b")
    message = str(raised.value)
    assert "output00000001.xml" in message
    assert "output00000001_cells.mat" in message
    assert "thread count" in message


def test_gate_b_refuses_a_file_present_in_only_one_run(tmp_path):
    write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z")
    write_run(tmp_path / "b", runtime="0.7190", stamp="2026-12-29T15:34:41Z")
    (tmp_path / "a" / "output00000002.xml").write_text("<MultiCellDS/>\n")

    with pytest.raises(RepeatNotIdenticalError, match="only in the first run"):
        check_repeat_is_identical(tmp_path / "a", tmp_path / "b")


def test_gate_b_refuses_a_different_simulated_duration(tmp_path):
    """The trap. The SVG holds two time strings; stripping both would let a run of the wrong
    duration compare equal. Only the wall-clock footer may be removed."""
    write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z", simulated="0")
    write_run(tmp_path / "b", runtime="0.8120", stamp="2026-12-29T15:40:02Z", simulated="2")

    report = compare_run_outputs(tmp_path / "a", tmp_path / "b")
    assert "output00000001.svg" in report.differing
    assert "output00000001.svg" not in report.provenance_only


def test_gate_b_leaves_a_mat_file_strict(tmp_path):
    """A suffix this module has not measured is compared verbatim: a new output format starts
    strict and is noticed, rather than excused by a canonicalisation written for another file."""
    first = write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z")
    (first / "output00000001_cells.mat").write_bytes(
        b"<current_runtime>0.7190</current_runtime>"
    )
    assert canonical_bytes(first / "output00000001_cells.mat") == (
        b"<current_runtime>0.7190</current_runtime>"
    )


# -------------------------------------------------------------------------------- gate B passing


def test_gate_b_passes_when_only_provenance_differs(tmp_path):
    """The honest repeat: 2 of 3 files differ on provenance alone, and the gate says so by name
    rather than calling them identical."""
    write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z")
    write_run(tmp_path / "b", runtime="0.8120", stamp="2026-12-29T15:40:02Z")

    report = check_repeat_is_identical(tmp_path / "a", tmp_path / "b")
    assert report.compared == 3
    assert report.identical == ("output00000001_cells.mat",)
    assert set(report.provenance_only) == {"output00000001.svg", "output00000001.xml"}
    assert report.ok
    assert report.describe() == (
        "gate B ok: 1/3 files identical, 2 provenance-only, 0 differing"
    )


def test_gate_b_reports_a_byte_perfect_repeat_as_byte_perfect(tmp_path):
    """The raw digest is taken first, so a run that needed no normalisation is not reported as
    "equal after normalisation" — the distinction is what tells a strengthening engine from a
    widening canonicalisation."""
    write_run(tmp_path / "a", runtime="0.7190", stamp="2026-12-29T15:34:41Z")
    write_run(tmp_path / "b", runtime="0.7190", stamp="2026-12-29T15:34:41Z")

    report = check_repeat_is_identical(tmp_path / "a", tmp_path / "b")
    assert len(report.identical) == 3
    assert report.provenance_only == ()


def test_gate_b_walks_subdirectories(tmp_path):
    """PhysiCell writes one directory per episode here, so the comparison has to recurse."""
    write_run(tmp_path / "a" / "episode00000000", runtime="0.71", stamp="2026-12-29T15:34:41Z")
    write_run(tmp_path / "b" / "episode00000000", runtime="0.84", stamp="2026-12-29T15:40:02Z")

    report = check_repeat_is_identical(tmp_path / "a", tmp_path / "b")
    assert report.compared == 3
    assert all(name.startswith("episode00000000/") for name in report.identical)


def test_canonical_bytes_removes_the_attributed_runtime_element(tmp_path):
    """`<current_runtime units="sec">` carries an attribute. A regex closing the tag straight after
    the name matches nothing here, silently, and every repeat then looks like a real difference."""
    path = tmp_path / "output00000001.xml"
    path.write_text(output_xml(runtime="0.324645", stamp="2026-12-29T15:34:41Z"))

    canonical = canonical_bytes(path).decode()
    assert "<current_runtime/>" in canonical
    assert "0.324645" not in canonical
    assert "units=" not in canonical
    assert "<cellular_information>412</cellular_information>" in canonical


# ------------------------------------------------------------------------------- gate C refusing


def test_gate_c_refuses_a_field_that_is_identically_zero():
    """The measured case: with `diffusion_coefficient = 0` and no Dirichlet condition, the bare
    engine leaves `drug_1` at zero in all 3969 voxels however much dose was commanded."""
    with pytest.raises(DoseDidNotArriveError) as raised:
        check_dose_arrived(np.zeros(3969), substrate="drug_1")
    message = str(raised.value)
    assert "all 3969 voxels" in message
    assert "diffusion coefficient" in message


def test_gate_c_refuses_a_dose_that_arrived_elsewhere():
    """Nothing-arrived and arrived-somewhere-else are different defects and read differently: the
    first is a control loop that never wrote, the second is one that aimed wrong."""
    values = np.zeros(9)
    values[8] = 1.5
    region = np.zeros(9, dtype=bool)
    region[0] = True

    with pytest.raises(DoseDidNotArriveError, match="arrived somewhere else"):
        check_dose_arrived(values, substrate="drug_1", region=region)


def test_gate_c_refuses_a_dosed_control():
    """An untreated arm states its intent with expect_dose=False, and that is not a way to pass."""
    with pytest.raises(DoseDidNotArriveError, match="control received the drug"):
        check_dose_arrived(np.array([0.0, 0.0, 0.3]), substrate="drug_1", expect_dose=False)


def test_gate_c_refuses_a_mask_of_the_wrong_mesh():
    with pytest.raises(DoseDidNotArriveError, match="not the same mesh"):
        check_dose_arrived(
            np.ones(9), substrate="drug_1", region=np.ones(4, dtype=bool)
        )


def test_gate_c_refuses_an_empty_field():
    with pytest.raises(DoseDidNotArriveError, match="field is empty"):
        check_dose_arrived(np.zeros(0), substrate="drug_1")


def test_gate_c_refuses_a_field_at_exactly_the_threshold():
    """The threshold is exclusive: a voxel counts as reached above it, not at it. A dose that
    exactly equals the initial condition has not arrived."""
    with pytest.raises(DoseDidNotArriveError):
        check_dose_arrived(np.full(9, 0.2), substrate="drug_1", threshold=0.2)


# -------------------------------------------------------------------------------- gate C passing


def test_gate_c_passes_on_an_injected_field():
    values = np.zeros(3969)
    values[1900:1910] = 0.4

    report = check_dose_arrived(values, substrate="drug_1")
    assert report.reached == 10
    assert report.peak == pytest.approx(0.4)
    assert report.mean == pytest.approx(4.0 / 3969)
    assert report.describe() == "gate C ok: drug_1 reached 10/3969 voxels, peak 0.4"


def test_gate_c_passes_on_an_aimed_field_and_measures_the_outside():
    values = np.zeros(9)
    values[:2] = 0.5
    region = np.zeros(9, dtype=bool)
    region[:3] = True

    report = check_dose_arrived(values, substrate="drug_1", region=region)
    assert (report.region_voxels, report.region_reached) == (3, 2)
    assert report.region_peak == pytest.approx(0.5)
    assert report.outside_peak == pytest.approx(0.0)
    assert report.describe() == "gate C ok: drug_1 reached 2/9 voxels (2 in region), peak 0.5"


def test_gate_c_passes_on_an_untreated_control():
    report = check_dose_arrived(np.zeros(9), substrate="drug_1", expect_dose=False)
    assert report.ok
    assert report.reached == 0


def test_read_dose_never_raises_on_the_failing_field():
    """The reader is separate from the verdict so a refusal can be described before it is raised —
    the run record holds the numbers of a void run too."""
    report = read_dose(np.zeros(3969), substrate="drug_1")
    assert report.reached == 0
    assert report.ok
    assert report.describe() == "gate C ok: drug_1 reached 0/3969 voxels, peak 0"


def test_read_dose_accepts_a_two_dimensional_field():
    """`Frame.of` returns one row per substrate, so a caller slicing wrong arrives with a 2-D
    array. Flattening is the documented behaviour, not an accident."""
    report = read_dose(np.array([[0.0, 0.1], [0.0, 0.0]]), substrate="drug_1")
    assert (report.voxels, report.reached) == (4, 1)
