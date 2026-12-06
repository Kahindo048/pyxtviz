"""``pyxtviz.data.gap_types``: which units have gaps, a late entry or an early exit.

The calendar of the panel runs from its first to its last period.  A unit is described by what
happens outside and inside its own span:

* ``late_entry``: first observed after the first period of the panel;
* ``early_exit``: last observed before the last period of the panel;
* ``internal_gap``: absent from at least one period between its first and last observation.

A unit can have several of these (its *type* joins them with ``"+"``); a unit with none is
``complete``.  The numbers are those of ``PanelData.gap_types()`` of ``pyxtpanel``, computed here
from the calendar positions so that any panel of the extension protocol can be drawn.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang

from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd
    from numpy.typing import NDArray

__all__ = ["COMPLETE", "FLAGS", "GapTypesData", "gap_types"]

#: The three things that can happen to a unit, in the order they are joined to make its type.
FLAGS = ("late_entry", "early_exit", "internal_gap")

#: The type of a unit with none of them.
COMPLETE = "complete"


@dataclass(frozen=True)
class GapTypesData(Result):
    """What ``gap_types`` draws.

    Attributes
    ----------
    types
        The types that occur (``"complete"``, ``"late_entry"``, ``"late_entry+internal_gap"``...),
        the most frequent first, ties in alphabetical order.
    units
        Number of units of each type.
    share
        Share of the units of each type, between 0 and 1.
    gap_lengths
        The distinct lengths (in periods) of the internal gaps, increasing.
    gap_counts
        Number of internal gaps of each length.
    unit_types
        The type of each unit, in the order of the units of the panel.
    labels
        Identifier of each unit, in the same order.
    n_periods
        Periods of the calendar of the panel (first to last, every step).
    """

    types: tuple[str, ...]
    units: IntArray
    share: np.ndarray
    gap_lengths: IntArray
    gap_counts: IntArray
    unit_types: NDArray[np.object_]
    labels: np.ndarray
    n_periods: int

    @property
    def n_units(self) -> int:
        """Number of units of the panel."""
        return int(self.units.sum())

    @property
    def n_complete(self) -> int:
        """Units observed in every period of the calendar."""
        return int(self.units[self.types.index(COMPLETE)]) if COMPLETE in self.types else 0

    @property
    def n_gaps(self) -> int:
        """Number of internal gaps (a unit absent twice in a row counts one gap of length 2)."""
        return int(self.gap_counts.sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the number and the share of units of each type.

        Returns
        -------
        pandas.DataFrame
            One row per type (index ``type``), the most frequent first: ``units`` and ``share``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"units": self.units, "share": self.share}, index=pd.Index(self.types, name="type")
        )


def gap_types(panel: ExtendedPanelLike, *, lang: Lang | None = None) -> GapTypesData:
    """Classify the absences of each unit relative to the calendar of the panel.

    Parameters
    ----------
    panel
        The declared panel.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    GapTypesData
        The count of units by type and the distribution of the gap lengths.
    """
    arrays = panel.arrays([])
    time, unit = arrays.time_index, arrays.unit_of_row
    low, high = int(np.min(time)), int(np.max(time))
    first, last = time[arrays.offsets[:-1]], time[arrays.offsets[1:] - 1]

    jump = np.diff(time) - 1  # periods missing between a row and the next
    jump = np.where(unit[1:] == unit[:-1], jump, 0)
    gap = jump > 0
    n_gaps = np.bincount(unit[1:][gap], minlength=arrays.n_units)

    code = (
        (first > low).astype(np.int64)
        + 2 * (last < high).astype(np.int64)
        + 4 * (n_gaps > 0).astype(np.int64)
    )  # bit 0 late entry, bit 1 early exit, bit 2 internal gap
    names = np.array(
        ["+".join(f for i, f in enumerate(FLAGS) if c >> i & 1) or COMPLETE for c in range(8)],
        dtype=object,
    )
    counts = np.bincount(code, minlength=8)
    present = np.flatnonzero(counts)
    order = sorted(present, key=lambda c: (-int(counts[c]), str(names[c])))
    lengths, per_length = np.unique(jump[gap], return_counts=True)
    return GapTypesData(
        types=tuple(str(names[c]) for c in order),
        units=counts[order].astype(np.int64),
        share=counts[order] / arrays.n_units,
        gap_lengths=lengths.astype(np.int64),
        gap_counts=per_length.astype(np.int64),
        unit_types=names[code],
        labels=arrays.unit_labels,
        n_periods=high - low + 1,
    )
