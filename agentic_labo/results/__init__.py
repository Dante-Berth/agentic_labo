"""Readers: a finished run's output tree turned into arrays and numbers.

Impure, like `backend/`, because a reader by definition reads a file. The division of labour is
that a reader returns **data**, never a verdict: what the numbers mean is a gate's business
(`backend/gates.py`) or a summary's (`summaries/`, pure). That is what lets gate C's verdict be
tested on arrays built in three lines, with no `.mat` file in the repository.

`backend/` may import this; this imports nothing of `backend/`.
"""

from agentic_labo.results.cells import (
    AmbiguousLabelError,
    CellFrame,
    Label,
    UnknownLabelError,
    cell_frames,
    cell_labels,
    cell_type_names,
    frame_xml_for,
    read_cells,
)
from agentic_labo.results.microenvironment import (
    Frame,
    OutputUnreadableError,
    UnknownSubstrateError,
    microenvironment_frames,
    read_microenvironment,
    substrate_names,
)

__all__ = [
    "AmbiguousLabelError",
    "CellFrame",
    "Frame",
    "Label",
    "OutputUnreadableError",
    "UnknownLabelError",
    "UnknownSubstrateError",
    "cell_frames",
    "cell_labels",
    "cell_type_names",
    "frame_xml_for",
    "microenvironment_frames",
    "read_cells",
    "read_microenvironment",
    "substrate_names",
]
