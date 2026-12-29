"""Read a PhysiCell microenvironment frame. The smallest reader gate C needs, and no more.

PhysiCell writes one `output<NNNNNNNN>_microenvironment0.mat` per save, a MATLAB level-4 file
holding a single matrix of shape **(4 + n_substrates, n_voxels)**:

| Row | Content |
|---|---|
| 0, 1, 2 | the voxel centre, x y z, in µm |
| 3 | the voxel volume, in µm³ |
| 4 + ID | the density of the substrate declared with that `ID` in the settings XML |

Measured 2026-12-29 on PhysiCell 1.14.2: the matrix is named `multiscale_microenvironment`, and a
64 µm domain at `dx = 1.0` gives 3969 = 63² voxels for five substrates, so shape (9, 3969).

The substrate order is read from the XML rather than assumed, and `substrate_names` refuses a file
whose `ID` attributes are not 0, 1, 2 … in declaration order — the row offset depends on that, so
it is checked instead of trusted.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.io

COORDINATE_ROWS = 3
VOLUME_ROW = 3
HEADER_ROWS = 4

VARIABLE = re.compile(r'<variable\s+name="([^"]+)"[^>]*\bID="(\d+)"', re.DOTALL)
MICROENVIRONMENT = re.compile(r"^(output\d+|initial|final)_microenvironment(\d+)\.mat$")


class OutputUnreadableError(RuntimeError):
    """The file is not the microenvironment matrix this reader expects."""


class UnknownSubstrateError(KeyError):
    """A substrate was asked for by a name the run does not declare."""


@dataclass(frozen=True)
class Frame:
    """One microenvironment save: where the voxels are, and what is in them."""

    source: str
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray
    volume: np.ndarray
    substrates: Mapping[str, np.ndarray]

    @property
    def voxels(self) -> int:
        return int(self.x.size)

    def of(self, substrate: str) -> np.ndarray:
        """The density of one substrate, per voxel."""
        try:
            return self.substrates[substrate]
        except KeyError:
            raise UnknownSubstrateError(
                f"{substrate!r} is not in this run; it declares "
                f"{sorted(self.substrates)}. A substrate renamed in the XML and not in the "
                "analysis is read as absent, never as zero."
            ) from None

    def within(self, radius: float, *, centre: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
        """A boolean voxel mask: the disc a dose was aimed at, in the mesh's own coordinates.

        The mesh is *not* centred on the origin in every model — the 64 µm domain measured here
        runs from 0.5 to 62.5 µm — so the centre is given, never inferred.
        """
        return (self.x - centre[0]) ** 2 + (self.y - centre[1]) ** 2 <= radius**2

    @property
    def mesh_centre(self) -> tuple[float, float]:
        """The midpoint of the voxel centres, for a caller that wants the geometric middle."""
        return (float((self.x.min() + self.x.max()) / 2), float((self.y.min() + self.y.max()) / 2))


def substrate_names(xml_text: str) -> tuple[str, ...]:
    """The substrates a settings XML declares, in row order. Pure: text in, names out."""
    found = VARIABLE.findall(xml_text)
    if not found:
        raise OutputUnreadableError(
            "the settings XML declares no <variable name=... ID=...>, so no substrate row can be "
            "named. Without the names the matrix is an anonymous block of numbers."
        )
    names = tuple(name for name, _ in found)
    identifiers = [int(number) for _, number in found]
    if identifiers != list(range(len(identifiers))):
        raise OutputUnreadableError(
            f"the substrate IDs are {identifiers}, not 0..{len(identifiers) - 1} in declaration "
            "order. Row 4 + ID is how a substrate is located in the matrix, so a gap or a "
            "reordering has to be refused rather than guessed around."
        )
    if len(set(names)) != len(names):
        raise OutputUnreadableError(f"two substrates share a name in {names}")
    return names


def read_microenvironment(path: Path, *, names: Sequence[str]) -> Frame:
    """Load one `*_microenvironment<N>.mat` and name its substrate rows."""
    if not path.is_file():
        raise OutputUnreadableError(f"{path} does not exist")
    loaded = scipy.io.loadmat(str(path))
    matrices = {key: value for key, value in loaded.items() if not key.startswith("__")}
    if len(matrices) != 1:
        raise OutputUnreadableError(
            f"{path} holds {sorted(matrices)}; one matrix was expected"
        )
    matrix = next(iter(matrices.values()))
    if matrix.ndim != 2:
        raise OutputUnreadableError(f"{path} holds a {matrix.ndim}-dimensional array")

    expected = HEADER_ROWS + len(names)
    if matrix.shape[0] != expected:
        raise OutputUnreadableError(
            f"{path} has {matrix.shape[0]} rows and the settings XML declares {len(names)} "
            f"substrates, so {expected} were expected. The output and the configuration are not "
            "from the same run, and reading row 4 + ID would silently return another substrate."
        )

    return Frame(
        source=str(path),
        x=np.asarray(matrix[0], dtype=float),
        y=np.asarray(matrix[1], dtype=float),
        z=np.asarray(matrix[2], dtype=float),
        volume=np.asarray(matrix[VOLUME_ROW], dtype=float),
        substrates={
            name: np.asarray(matrix[HEADER_ROWS + index], dtype=float)
            for index, name in enumerate(names)
        },
    )


def microenvironment_frames(directory: Path) -> list[Path]:
    """Every `output*_microenvironment*.mat` under a run's output tree, in save order.

    `initial_` and `final_` are excluded: they duplicate the first and last save, and counting
    them would make a "the dose was never non-zero" statement rest on the same frame twice.
    """
    found = [
        path
        for path in directory.rglob("*_microenvironment*.mat")
        if (match := MICROENVIRONMENT.match(path.name)) and match.group(1).startswith("output")
    ]
    return sorted(found)
