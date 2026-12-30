"""The forward model of [R1](../../PREREG.md): a parameter point in, four pseudo-biopsies out.

This module touches the world — it writes settings files and reads run directories — so it is not
importable from `domain/`, `summaries/` or `explore/`. The arithmetic it needs lives there and is
only called from here.

The observation is deliberately thin. Four times, three numbers each: the tumor count, the radius
of gyration of the tumor cells, and the median nearest-neighbour spacing between them. A biopsy
does not return a cell-by-cell dump of a tumor, and a calibration that only works on one would not
be a calibration of anything that exists.

The third channel exists because of what R1 measured. With the count and the radius alone, the
adhesion was not recovered: both searches reached the same discrepancy at opposite adhesions, so
the data fit equally either way. The radius of gyration is extensive -- it grows with the count --
and on this domain it also saturates against the wall, which is why it answers the adhesion
non-monotonically. The spacing is intensive and local, and a probe of 17 runs found it ordering
the adhesion monotonically at a matched count, over a range of 9 seed sd. A local density at five
radii was measured in the same probe and rejected: at every radius it tracked the rate (7-9 sd)
far more than the adhesion (1.6-2.6 sd), so it would have added a second reading of the count.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from agentic_labo.backend.batch import RunSpec
from agentic_labo.backend.model import ModelDeclaration
from agentic_labo.backend.settings import (
    enable_save,
    set_cell_parameter,
    set_max_time,
    set_save_interval,
    set_seed,
)
from agentic_labo.results import cell_frames, cell_type_names, frame_xml_for, read_cells
from agentic_labo.summaries import neighbor_spacing, radius_of_gyration
from agentic_labo.summaries.discrepancy import Channel, discrepancy

# Every one of these is registered in PREREG.md R1 and must not be changed while it is open.
HORIZON = 720.0
INTERVAL = 180.0
BIOPSIES = (180.0, 360.0, 540.0, 720.0)
SIMULATION_SEED = 5
COUNT_NOISE = 0.1                                   # lognormal, in logarithm
RADIUS_NOISE = 1.0                                  # micrometres, additive

# Added for R2. The spacing channel's noise is set the same way R1 set the radius': about four
# times the run-to-run spread over simulation seeds, measured on the configured model (0.0144 um
# for the spacing, 0.2557 um for the radius, which R1 declared at 1.0). It is not tuned to make
# the channel work -- it is the same rule applied to a second quantity.
SPACING_NOISE = 0.05                                # micrometres, additive
TUMOR = "tumor"
EPISODE = "episode00000000"                         # the engine runs 4 identical ones; see R1


@dataclass(frozen=True)
class Observation:
    """What one pseudo-biopsy series holds. The only thing a calibration is allowed to see."""

    times: tuple[float, ...]
    counts: tuple[float, ...]
    radii: tuple[float, ...]
    spacings: tuple[float, ...]

    def as_dict(self) -> dict[str, list[float]]:
        return {
            "times": list(self.times),
            "counts": list(self.counts),
            "radii": list(self.radii),
            "spacings": list(self.spacings),
        }

    @staticmethod
    def from_dict(written: dict) -> Observation:
        return Observation(
            times=tuple(written["times"]),
            counts=tuple(written["counts"]),
            radii=tuple(written["radii"]),
            spacings=tuple(written["spacings"]),
        )


def written_settings(
    stock_xml: Path,
    destination: Path,
    *,
    rate: float,
    adhesion: float,
    seed: int = SIMULATION_SEED,
    horizon: float = HORIZON,
    interval: float = INTERVAL,
) -> Path:
    """The configured settings file with two numbers changed, and SVG off because nothing reads it.

    ``stock_xml`` is read, never written: it lives in the operator's engine checkout, which this
    repository does not own and does not modify. Everything written goes under ``destination``.
    """
    text = stock_xml.read_text()
    text = set_cell_parameter(text, cell_type=TUMOR, element="rate", value=rate)
    text = set_cell_parameter(
        text, cell_type=TUMOR, element="cell_cell_adhesion_strength", value=adhesion
    )
    text = set_seed(text, seed)
    text = set_max_time(text, horizon)
    text = set_save_interval(text, interval, section="full_data")
    text = enable_save(text, False, section="SVG")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text)
    return destination


def spec_for(
    name: str,
    *,
    directory: Path,
    settings_xml: Path,
    rules_csv: Path,
    cells_csv: Path,
    model: ModelDeclaration | None = None,
) -> RunSpec:
    """One engine call, with the declaration it is allowed to be.

    `model` is gate D at the call: `run_once` compares the episodes this call actually wrote
    against `episodes_per_call` and writes the verdict into `run.json`. R1 and R2 ran with it
    `None`, so all 800 of their calls recorded "gate D not requested" -- a gate the repository
    declared and never asked. Keeping the default `None` is what let that happen silently, so a
    study that omits it is now the exception, not the shape of the code.
    """
    return RunSpec(
        name=name,
        directory=directory,
        settings_xml=settings_xml,
        rules_csv=rules_csv,
        extra_config=(cells_csv,),
        model=model,
    )


def frame_times(frames: list[Path]) -> list[float]:
    """Each frame's own simulated time, read from its XML rather than inferred from its index."""
    import re

    times = []
    for frame in frames:
        text = frame_xml_for(frame).read_text()
        found = re.search(r"<current_time[^>]*>([^<]+)</current_time>", text)
        if found is None:
            raise ValueError(f"{frame_xml_for(frame)} declares no current_time")
        times.append(float(found.group(1)))
    return times


def observe(run_directory: Path, settings_xml: Path, *, times=BIOPSIES) -> Observation:
    """Read the biopsy frames of one run. A missing biopsy time raises rather than shortens."""
    types = cell_type_names(settings_xml.read_text())
    frames = cell_frames(run_directory / "output" / EPISODE)
    available = frame_times(frames)
    counts, radii, spacings = [], [], []
    for wanted in times:
        matching = [
            frame for frame, moment in zip(frames, available, strict=True)
            if abs(moment - wanted) < 1e-6
        ]
        if len(matching) != 1:
            raise ValueError(
                f"{len(matching)} frames at t={wanted} min in {run_directory}; the run holds "
                f"{available}. A biopsy that is not there is not a biopsy of zero cells."
            )
        cells = read_cells(matching[0], types=types)
        mask = cells.of_type(TUMOR)
        counts.append(float(mask.sum()))
        xy = np.column_stack((cells.x[mask], cells.y[mask]))
        radii.append(float(radius_of_gyration(xy)))
        spacing = neighbor_spacing(xy)
        spacings.append(float(np.median(spacing)) if len(spacing) else float("nan"))
    return Observation(
        times=tuple(times),
        counts=tuple(counts),
        radii=tuple(radii),
        spacings=tuple(spacings),
    )


def with_measurement_noise(truth: Observation, rng: np.random.Generator) -> Observation:
    """The pseudo-biopsy: lognormal on the count, additive on the radius, as registered."""
    counts = np.asarray(truth.counts, float) * np.exp(
        rng.normal(0.0, COUNT_NOISE, size=len(truth.counts))
    )
    radii = np.asarray(truth.radii, float) + rng.normal(0.0, RADIUS_NOISE, size=len(truth.radii))
    spacings = np.asarray(truth.spacings, float) + rng.normal(
        0.0, SPACING_NOISE, size=len(truth.spacings)
    )
    return Observation(
        times=truth.times,
        counts=tuple(np.maximum(counts, 1.0)),       # a biopsy that found cells cannot report none
        radii=tuple(radii),
        spacings=tuple(np.maximum(spacings, 1e-6)),  # a spacing is a distance, never negative
    )


WEIGHTS = ("count", "radius", "spacing")


def score(
    observed: Observation,
    simulated: Observation | None,
    *,
    weights: dict[str, float] | None = None,
) -> float:
    """The discrepancy of one simulation against one pseudo-biopsy. A failed run is infinite.

    `weights` is [R3](../../PREREG.md): a weight *w* on a channel divides that channel by
    `scale / w`, so `None` and every weight at 1 are the same number — R1 and R2 are reproduced
    exactly, which arm A asserts as its own gate. A weight of 0 **removes** the channel, which is
    defined because the discrepancy is a mean over channels and not a sum.

    The weighting lives here, in the one definition of the metric the runs used, rather than in the
    analysis script. A second implementation of a discrepancy is a second thing able to disagree
    with the first, and nothing would say which of the two produced a published number.
    """
    if simulated is None:
        return float("inf")
    chosen = {name: 1.0 for name in WEIGHTS} if weights is None else dict(weights)
    if set(chosen) != set(WEIGHTS):
        raise ValueError(f"weights must name exactly {WEIGHTS}, got {sorted(chosen)}")
    if any(weight < 0 for weight in chosen.values()):
        raise ValueError(f"a negative channel weight is not a weighting: {chosen}")
    built = [
        Channel(
            name="count",
            observed=observed.counts,
            simulated=simulated.counts,
            scale=COUNT_NOISE / chosen["count"],
            log=True,
        )
        if chosen["count"]
        else None,
        Channel(
            name="radius",
            observed=observed.radii,
            simulated=simulated.radii,
            scale=RADIUS_NOISE / chosen["radius"],
        )
        if chosen["radius"]
        else None,
        Channel(
            name="spacing",
            observed=observed.spacings,
            simulated=simulated.spacings,
            scale=SPACING_NOISE / chosen["spacing"],
        )
        if chosen["spacing"]
        else None,
    ]
    kept = [channel for channel in built if channel is not None]
    if not kept:
        raise ValueError("every channel weighted to zero; that is not an observation")
    return discrepancy(*kept)
