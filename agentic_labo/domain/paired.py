"""Paired readings over seeds and conditions.

Every comparison in this repository is paired where the design allows it: the same layouts and
the same seeds across conditions, then the difference read pair by pair. That reads an effect an
unpaired comparison at the same simulation cost would miss.

This module is the generalisation of code written twice by hand in the PhD repository
(`exploration/immune_gym/gates.py` and `dt_stat.py`), with one behaviour deliberately changed:
those scripts align two conditions with ``sorted(set(a) & set(b))``, so a run that crashed
silently shrinks *n* and nobody sees it. Here a missing key is an error, and dropping it has to be
asked for.

Pure: no file, no process, no clock, no environment.
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping, Sequence
from typing import NamedTuple

import numpy as np

__all__ = [
    "PairedResult",
    "Spread",
    "UnpairedKeysError",
    "align_on_keys",
    "paired_difference",
    "spread",
]

_MIN_SEEDS = 5
"""LAW L3. Below this, a mean over seeds is an anecdote about a random number generator."""


class UnpairedKeysError(ValueError):
    """Two conditions do not cover the same (layout, seed) keys.

    Raised rather than silently intersecting, because an intersection hides a crashed run: the
    comparison still prints, with a smaller *n* nobody notices.
    """


class Spread(NamedTuple):
    """A reading over seeds: never a bare mean."""

    n: int
    mean: float
    sd: float
    """Sample standard deviation (ddof=1). ``nan`` for a single sample, which is undefined
    rather than zero."""

    @property
    def underpowered(self) -> bool:
        """True when fewer than five seeds back the mean (LAW L3)."""
        return self.n < _MIN_SEEDS

    def __str__(self) -> str:
        return f"{self.mean:+.3f} +- {self.sd:.3f} (n={self.n})"


class PairedResult(NamedTuple):
    """A paired difference, with what is needed to read it."""

    n: int
    mean: float
    """Mean of ``treatment - reference`` over the pairs."""
    se: float
    """Standard error of that mean. ``nan`` for a single pair."""
    t: float
    """``mean / se``. ``nan`` when the standard error is undefined or zero."""

    @property
    def underpowered(self) -> bool:
        return self.n < _MIN_SEEDS

    def __str__(self) -> str:
        return f"{self.mean:+.3f} se {self.se:.3f} t {self.t:+.1f} n={self.n}"


def spread(values: Sequence[float] | np.ndarray) -> Spread:
    """Mean and sample standard deviation of a reading over seeds.

    A single value gives ``sd = nan``: the spread of one sample is undefined, and reporting zero
    would claim a precision that was never measured.
    """
    a = np.asarray(values, dtype=float)
    if a.ndim != 1:
        raise ValueError(f"expected a 1-D sequence of readings, got shape {a.shape}")
    if a.size == 0:
        raise ValueError("no readings: a mean over nothing is not zero")
    if not np.isfinite(a).all():
        raise ValueError(f"{(~np.isfinite(a)).sum()} of {a.size} readings are not finite")
    sd = float(np.std(a, ddof=1)) if a.size > 1 else float("nan")
    return Spread(n=int(a.size), mean=float(a.mean()), sd=sd)


def align_on_keys(
    treatment: Mapping[Hashable, float],
    reference: Mapping[Hashable, float],
    *,
    drop_unpaired: bool = False,
) -> tuple[np.ndarray, np.ndarray, list[Hashable]]:
    """Align two conditions keyed by (layout, seed) into two arrays in a stable key order.

    Raises ``UnpairedKeysError`` when the key sets differ, naming the missing keys. Pass
    ``drop_unpaired=True`` to intersect instead — which is what the PhD scripts do implicitly, and
    which is only honest when the caller then reports the reduced *n*.
    """
    only_t = set(treatment) - set(reference)
    only_r = set(reference) - set(treatment)
    if (only_t or only_r) and not drop_unpaired:
        raise UnpairedKeysError(
            f"{len(only_t)} key(s) only in treatment {sorted(map(str, only_t))[:5]}, "
            f"{len(only_r)} only in reference {sorted(map(str, only_r))[:5]}; "
            "a crashed run shrinks n invisibly — pass drop_unpaired=True to intersect on purpose"
        )
    keys = sorted(set(treatment) & set(reference), key=repr)
    if not keys:
        raise UnpairedKeysError("the two conditions share no key, so nothing can be paired")
    return (
        np.array([treatment[k] for k in keys], dtype=float),
        np.array([reference[k] for k in keys], dtype=float),
        keys,
    )


def paired_difference(
    treatment: Sequence[float] | np.ndarray | Mapping[Hashable, float],
    reference: Sequence[float] | np.ndarray | Mapping[Hashable, float],
    *,
    drop_unpaired: bool = False,
) -> PairedResult:
    """Mean of ``treatment - reference`` over pairs, with its standard error and t.

    Accepts two sequences in matching order, or two mappings keyed by (layout, seed) — the
    mappings are safer, since a sequence pairs by position and position is easy to get wrong.

    A single pair gives ``se = nan`` and ``t = nan``: one difference carries no information about
    its own spread. ``t`` is also ``nan`` when every pair is identical, because a zero standard
    error makes the ratio meaningless rather than infinite.
    """
    if isinstance(treatment, Mapping) != isinstance(reference, Mapping):
        raise TypeError("pair two mappings or two sequences, not one of each")

    if isinstance(treatment, Mapping):
        assert isinstance(reference, Mapping)  # narrowed by the check above
        a, b, _ = align_on_keys(treatment, reference, drop_unpaired=drop_unpaired)
    else:
        a = np.asarray(treatment, dtype=float)
        b = np.asarray(reference, dtype=float)
        if a.shape != b.shape:
            raise UnpairedKeysError(
                f"sequences of different length cannot be paired: {a.shape} against {b.shape}"
            )

    d = a - b
    if d.size == 0:
        raise ValueError("no pairs")
    if not np.isfinite(d).all():
        raise ValueError(f"{(~np.isfinite(d)).sum()} of {d.size} differences are not finite")

    if d.size == 1:
        return PairedResult(n=1, mean=float(d[0]), se=float("nan"), t=float("nan"))

    se = float(np.std(d, ddof=1) / np.sqrt(d.size))
    t = float(d.mean() / se) if se > 0 else float("nan")
    return PairedResult(n=int(d.size), mean=float(d.mean()), se=se, t=t)
