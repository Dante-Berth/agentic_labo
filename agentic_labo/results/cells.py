"""Read a PhysiCell cell output frame. Every spatial summary starts here.

PhysiCell writes one `output<NNNNNNNN>_cells.mat` per save, a MATLAB level-4 file holding a single
matrix of shape **(n_rows, n_cells)**, one column per cell. The rows are not self-describing: the
frame's own XML, `output<NNNNNNNN>.xml`, carries a `<labels>` block that names them.

    <label index="0" size="1" units="none">ID</label>
    <label index="1" size="3" units="microns">position</label>
    <label index="4" size="1" units="cubic microns">total_volume</label>
    <label index="5" size="1" units="none">cell_type</label>

Measured 2026-12-29 on PhysiCell 1.14.2, this checkout's model: 76 labels, 133 rows, 294 cells.

Three facts that decide the shape of this module, all of them measured rather than assumed:

  * **The labels come from the frame, not from the settings XML.** The row set depends on the
    build — custom variables, the substrate count, the cell-type count all widen it — so reading
    it from the configuration would be reading a different file's idea of the layout.
  * **A label name is not unique.** `elapsed_time_in_phase` appears **twice** here, at index 8
    (the cycle phase) and index 25 (the death model). A dictionary keyed by name silently keeps
    one of them, and which one depends on insertion order. `of()` refuses an ambiguous name and
    names both indices.
  * **A row number cannot be guessed.** Row 20 of this frame is `pressure`, not `dead`: a
    multi-component label occupies `size` consecutive rows, so every offset after the first
    `size > 1` label is shifted. `position`, `orientation`, `velocity`, `death_rates`,
    `cell_adhesion_affinities`, `chemotactic_sensitivities` and a dozen more are multi-component
    in this frame alone.

A reader returns data, never a verdict. The gates are in `backend/gates.py`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.io

from agentic_labo.results.microenvironment import OutputUnreadableError

LABEL = re.compile(
    r'<label\s+index="(\d+)"\s+size="(\d+)"\s+units="([^"]*)">([^<]*)</label>',
    re.DOTALL,
)
CELL_DEFINITION = re.compile(r'<cell_definition\s+name="([^"]+)"[^>]*\bID="(\d+)"', re.DOTALL)
CELLS = re.compile(r"^(output\d+|initial|final)_cells\.mat$")

TYPE_LABEL = "cell_type"
POSITION_LABEL = "position"


class AmbiguousLabelError(KeyError):
    """A label name occurs more than once in this frame, so asking by name is not an answer."""


class UnknownLabelError(KeyError):
    """A row was asked for by a name the frame does not carry."""


@dataclass(frozen=True)
class Label:
    """One entry of the frame's `<labels>` block: where a quantity sits and how wide it is."""

    name: str
    index: int
    size: int
    units: str

    @property
    def rows(self) -> range:
        return range(self.index, self.index + self.size)


@dataclass(frozen=True)
class CellFrame:
    """One cell save: one column per cell, rows named by the frame's own label block."""

    source: str
    labels: tuple[Label, ...]
    matrix: np.ndarray
    type_names: Mapping[int, str] | None = None

    @property
    def cells(self) -> int:
        return int(self.matrix.shape[1])

    def occurrences(self, name: str) -> tuple[Label, ...]:
        """Every label of this name, in row order. Empty when the frame does not carry it."""
        return tuple(label for label in self.labels if label.name == name)

    def of(self, name: str, *, occurrence: int | None = None) -> np.ndarray:
        """One quantity. `(n_cells,)` when the label is scalar, `(size, n_cells)` when it is not.

        A name carried twice raises unless `occurrence` says which, because returning the first
        would be a guess about which of two unrelated quantities was wanted:
        `elapsed_time_in_phase` is the cycle phase at index 8 and the death model at index 25.
        """
        found = self.occurrences(name)
        if not found:
            raise UnknownLabelError(
                f"{name!r} is not a label of {self.source}; it carries {len(self.labels)} labels "
                f"over {self.matrix.shape[0]} rows. A label absent from a build is read as absent, "
                "never as zero."
            )
        if occurrence is None:
            if len(found) > 1:
                raise AmbiguousLabelError(
                    f"{name!r} occurs {len(found)} times in {self.source}, at indices "
                    f"{[label.index for label in found]}. Pass occurrence= to say which; they are "
                    "different quantities that happen to share a name."
                )
            label = found[0]
        else:
            try:
                label = found[occurrence]
            except IndexError:
                raise UnknownLabelError(
                    f"{name!r} occurs {len(found)} times in {self.source}; occurrence="
                    f"{occurrence} does not exist"
                ) from None
        rows = self.matrix[label.index : label.index + label.size]
        return rows[0] if label.size == 1 else rows

    def at(self, index: int) -> np.ndarray:
        """One raw row, for a caller that knows the index and wants no name resolution."""
        if not 0 <= index < self.matrix.shape[0]:
            raise UnknownLabelError(
                f"row {index} is outside {self.source}, which has {self.matrix.shape[0]} rows"
            )
        return self.matrix[index]

    @property
    def position(self) -> np.ndarray:
        """`(3, n_cells)` in µm. Named rather than sliced, because row 1 is only its start here."""
        return np.atleast_2d(self.of(POSITION_LABEL))

    @property
    def x(self) -> np.ndarray:
        return self.position[0]

    @property
    def y(self) -> np.ndarray:
        return self.position[1]

    @property
    def z(self) -> np.ndarray:
        return self.position[2]

    @property
    def type_ids(self) -> np.ndarray:
        """The `cell_type` column as integers. PhysiCell stores it as a float."""
        return self.of(TYPE_LABEL).astype(int)

    def of_type(self, name: str) -> np.ndarray:
        """A boolean cell mask. Raises when the name is not a declared cell definition."""
        if self.type_names is None:
            raise UnknownLabelError(
                f"{self.source} was read with no cell-type names, so {name!r} cannot be resolved; "
                "pass types=cell_type_names(settings_xml) to read_cells"
            )
        for identifier, declared in self.type_names.items():
            if declared == name:
                return self.type_ids == identifier
        raise UnknownLabelError(
            f"{name!r} is not a cell definition of this run; it declares "
            f"{sorted(self.type_names.values())}"
        )

    def count_by_type(self) -> dict[str, int]:
        """One count per declared cell definition, including the ones with no cell left.

        A type at zero has to appear: a dictionary built from the column values alone drops the
        extinct types, and an extinct type is usually the result.
        """
        if self.type_names is None:
            raise UnknownLabelError(
                f"{self.source} was read with no cell-type names; pass types= to read_cells"
            )
        identifiers = self.type_ids
        return {
            name: int((identifiers == identifier).sum())
            for identifier, name in sorted(self.type_names.items())
        }


def cell_labels(frame_xml_text: str) -> tuple[Label, ...]:
    """The frame's label block, in row order. Pure: text in, labels out.

    Refuses a block whose declared indices do not tile the rows from 0 without gap or overlap. The
    index is the row offset, so a gap is not a cosmetic defect: every label after it would be read
    one row off, silently, and the values returned would be another quantity entirely.
    """
    found = LABEL.findall(frame_xml_text)
    if not found:
        raise OutputUnreadableError(
            "the frame XML carries no <label index=... size=... units=...>, so the rows of the "
            "cell matrix cannot be named. Without it the matrix is an anonymous block of numbers "
            "whose row 20 might be pressure or might be dead."
        )
    labels = tuple(
        Label(name=name.strip(), index=int(index), size=int(size), units=units)
        for index, size, units, name in found
    )
    offset = 0
    for label in labels:
        if label.size < 1:
            raise OutputUnreadableError(f"label {label.name!r} declares size {label.size}")
        if label.index != offset:
            raise OutputUnreadableError(
                f"label {label.name!r} declares index {label.index} where the labels before it "
                f"end at {offset}. The index is the row offset, so a gap or an overlap shifts "
                "every label after it and the wrong quantity is returned under the right name."
            )
        offset += label.size
    return labels


def cell_type_names(settings_xml_text: str) -> dict[int, str]:
    """The cell definitions a settings XML declares, by `ID`. Pure: text in, names out.

    Unlike the substrates, the IDs are not required to be 0..n-1: the `cell_type` column holds the
    ID itself, not a row offset, so a gap is readable. Duplicates are refused.
    """
    found = CELL_DEFINITION.findall(settings_xml_text)
    if not found:
        raise OutputUnreadableError(
            "the settings XML declares no <cell_definition name=... ID=...>, so the cell_type "
            "column cannot be named"
        )
    names: dict[int, str] = {}
    for name, identifier in found:
        key = int(identifier)
        if key in names:
            raise OutputUnreadableError(
                f"two cell definitions share ID {key}: {names[key]!r} and {name!r}"
            )
        names[key] = name
    if len(set(names.values())) != len(names):
        raise OutputUnreadableError(
            f"two cell definitions share a name in {sorted(names.values())}"
        )
    return names


def frame_xml_for(cells_mat: Path) -> Path:
    """The XML written beside a `*_cells.mat`, which is where its labels live."""
    name = cells_mat.name
    if not name.endswith("_cells.mat"):
        raise OutputUnreadableError(f"{cells_mat} is not a *_cells.mat file")
    return cells_mat.with_name(name[: -len("_cells.mat")] + ".xml")


def read_cells(
    path: Path,
    *,
    labels: Sequence[Label] | None = None,
    types: Mapping[int, str] | None = None,
) -> CellFrame:
    """Load one `*_cells.mat` and name its rows.

    `labels` defaults to the label block of the XML written beside it, which is the only file that
    describes this frame. Passing them explicitly is for a caller reading many frames of one run,
    where re-parsing the XML per frame is waste — the row count is still checked against them.
    """
    path = Path(path)
    if not path.is_file():
        raise OutputUnreadableError(f"{path} does not exist")
    if labels is None:
        sidecar = frame_xml_for(path)
        if not sidecar.is_file():
            raise OutputUnreadableError(
                f"{sidecar} is absent, so the rows of {path.name} cannot be named. Pass labels= "
                "if the XML was not kept."
            )
        labels = cell_labels(sidecar.read_text())

    loaded = scipy.io.loadmat(str(path))
    matrices = {key: value for key, value in loaded.items() if not key.startswith("__")}
    if len(matrices) != 1:
        raise OutputUnreadableError(f"{path} holds {sorted(matrices)}; one matrix was expected")
    matrix = next(iter(matrices.values()))
    if matrix.ndim != 2:
        raise OutputUnreadableError(f"{path} holds a {matrix.ndim}-dimensional array")

    expected = sum(label.size for label in labels)
    if matrix.shape[0] != expected:
        raise OutputUnreadableError(
            f"{path} has {matrix.shape[0]} rows and its labels describe {expected}. The frame and "
            "the label block are not from the same build, and every row would be read under "
            "another row's name."
        )
    if types is not None:
        declared = set(types)
        present = {int(value) for value in matrix[_type_row(labels)]} if matrix.shape[1] else set()
        unknown = sorted(present - declared)
        if unknown:
            raise OutputUnreadableError(
                f"{path} holds cell_type {unknown}, which the settings XML does not declare; it "
                f"declares {sorted(declared)}. The output and the configuration are not from the "
                "same run."
            )

    return CellFrame(
        source=str(path),
        labels=tuple(labels),
        matrix=np.asarray(matrix, dtype=float),
        type_names=dict(types) if types is not None else None,
    )


def _type_row(labels: Sequence[Label]) -> int:
    for label in labels:
        if label.name == TYPE_LABEL:
            return label.index
    raise OutputUnreadableError(
        f"the label block declares no {TYPE_LABEL!r}, so cell types cannot be checked"
    )


def cell_frames(directory: Path) -> list[Path]:
    """Every `output*_cells.mat` under a run's output tree, in save order.

    `initial_` and `final_` are excluded for the same reason as in the microenvironment reader:
    they duplicate the first and last save, and a statement counted over them rests twice on one
    frame.
    """
    return sorted(
        path
        for path in Path(directory).rglob("*_cells.mat")
        if (match := CELLS.match(path.name)) and match.group(1).startswith("output")
    )
