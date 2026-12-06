"""``pyxtviz.data.units_timeline``: the observed life of each unit, as a Gantt chart.

For every unit drawn, the runs of consecutive periods in which it has a row.  A gap in the calendar
ends a run and starts another one, so that a unit with holes is several bars.  The units are
ordered by their first period, then by their last one, then by label.  A panel with many units
draws a reproducible sample of ``DEFAULT_SAMPLE``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang

from pyxtviz.data._common import UnitSelection, resolve_time, select_units
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "UnitsTimelineData", "units_timeline"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 40


@dataclass(frozen=True)
class UnitsTimelineData(Result):
    """What ``units_timeline`` draws.

    Attributes
    ----------
    selection
        The units drawn and how they were chosen.
    labels
        Identifier of each row, in the order drawn (first period, last period, label).
    order
        Code of the unit of each row.
    first, last
        First and last observed position of each unit in the window.
    segment_row, segment_start, segment_length
        The runs of consecutive periods: the row, the first position and the number of periods.
    """

    selection: UnitSelection
    labels: np.ndarray
    order: IntArray
    first: IntArray
    last: IntArray
    segment_row: IntArray
    segment_start: IntArray
    segment_length: IntArray

    @property
    def n_units(self) -> int:
        """Units drawn."""
        return int(self.order.size)

    @property
    def n_segments(self) -> int:
        """Bars drawn (a unit with holes has several)."""
        return int(self.segment_row.size)

    def to_frame(self) -> pd.DataFrame:
        """Return the runs as a table.

        Returns
        -------
        pandas.DataFrame
            One row per run: ``unit``, ``start`` (calendar position) and ``length`` (periods).
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "unit": self.labels[self.segment_row],
                "start": self.segment_start,
                "length": self.segment_length,
            }
        )


def units_timeline(
    panel: ExtendedPanelLike,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    lang: Lang | None = None,
) -> UnitsTimelineData:
    """Find the runs of consecutive periods in which each unit is observed.

    Parameters
    ----------
    panel
        The declared panel.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitsTimelineData
        The runs of each unit.

    Raises
    ------
    VizError
        If the time window holds no observation, or a unit asked for is not in the panel.
    """
    arrays = panel.arrays([])
    window = resolve_time(panel, arrays, time, lang=lang)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        lang=lang,
    )
    keep = window.mask & selection.row_mask(arrays.unit_of_row)
    unit = arrays.unit_of_row[keep]
    period = arrays.time_index[keep]
    drawn = np.unique(unit)  # selected units that have a row in the window
    start = np.full(arrays.n_units, np.iinfo(np.int64).max, dtype=np.int64)
    stop = np.full(arrays.n_units, -1, dtype=np.int64)
    np.minimum.at(start, unit, period)
    np.maximum.at(stop, unit, period)
    ranking = np.lexsort((arrays.unit_labels[drawn].astype(str), stop[drawn], start[drawn]))
    order = drawn[ranking].astype(np.int64)
    row_of_unit = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_unit[order] = np.arange(order.size)
    # rows are sorted by unit then period: a new run starts where the unit changes or a period is
    # skipped
    breaks = np.ones(unit.size, dtype=bool)
    breaks[1:] = (unit[1:] != unit[:-1]) | (period[1:] != period[:-1] + 1)
    run = np.cumsum(breaks) - 1
    first_row = np.flatnonzero(breaks)
    length = np.bincount(run).astype(np.int64)
    segment_row = row_of_unit[unit[first_row]]
    segment_start = period[first_row].astype(np.int64)
    arrange = np.lexsort((segment_start, segment_row))
    return UnitsTimelineData(
        selection=selection,
        labels=arrays.unit_labels[order],
        order=order,
        first=start[order],
        last=stop[order],
        segment_row=segment_row[arrange],
        segment_start=segment_start[arrange],
        segment_length=length[arrange],
    )
