"""``pyxtviz.data.entry_exit_cohorts``: when units enter and leave, by cohort of entry.

A unit enters in the first period of the window in which it has a row and leaves after the last
one.  The units that enter in the same period form a *cohort*.  For every cohort and every
period from its entry, the share of its units that have a row in the period is computed (it falls
below 1 when units leave, or have holes).  Entries and exits are counted by period: the units
present in the first period of the window are the *initial* ones (their entry is not observed),
and the units still present in the last period do not exit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import resolve_time
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["EntryExitCohortsData", "entry_exit_cohorts"]


@dataclass(frozen=True)
class EntryExitCohortsData(Result):
    """What ``entry_exit_cohorts`` draws.

    Attributes
    ----------
    positions
        Calendar position of each period, from the first to the last of the window.
    cohorts
        Position of the entry of each cohort (the first one holds the initial units).
    size
        Units of each cohort.
    share
        ``(n_cohorts, n_periods)`` share of the cohort observed in the period (``NaN`` before the
        entry of the cohort).
    entries, exits
        Units that enter and that leave after each period (the first period has no entry, the
        last no exit).
    n_units
        Units observed in the window.
    """

    positions: IntArray
    cohorts: IntArray
    size: IntArray
    share: FloatArray
    entries: IntArray
    exits: IntArray
    n_units: int

    @property
    def n_initial(self) -> int:
        """Units already there in the first period of the window."""
        return int(self.size[0]) if self.cohorts[0] == self.positions[0] else 0

    def to_frame(self) -> pd.DataFrame:
        """Return the share of each cohort in each period.

        Returns
        -------
        pandas.DataFrame
            One row per cohort (index ``entry``, the position of its first period), one column
            per period (its position), and the size of the cohort in ``size``.
        """
        import pandas as pd

        frame = pd.DataFrame(
            self.share,
            index=pd.Index(self.cohorts, name="entry"),
            columns=pd.Index(self.positions, name="position"),
        )
        frame.insert(0, "size", self.size)
        return frame


def entry_exit_cohorts(
    panel: ExtendedPanelLike,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> EntryExitCohortsData:
    """Group the units by period of entry and follow each cohort.

    Parameters
    ----------
    panel
        The declared panel.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EntryExitCohortsData
        The cohorts, their survival and the entries and exits of each period.

    Raises
    ------
    VizError
        If the time window holds no observation.
    """
    arrays = panel.arrays([])
    window = resolve_time(panel, arrays, time, lang=lang)
    unit = arrays.unit_of_row[window.mask]
    period = arrays.time_index[window.mask]
    low, high = int(np.min(period)), int(np.max(period))
    width = high - low + 1
    present = np.zeros((arrays.n_units, width), dtype=bool)
    present[unit, period - low] = True
    seen = present.any(axis=1)
    present = present[seen]
    first = np.argmax(present, axis=1)
    last = width - 1 - np.argmax(present[:, ::-1], axis=1)
    cohorts, code = np.unique(first, return_inverse=True)
    size = np.bincount(code).astype(np.int64)
    alive = np.zeros((cohorts.size, width))
    np.add.at(alive, code, present.astype(float))
    share = alive / size[:, None]
    for row, start in enumerate(cohorts):
        share[row, :start] = np.nan
    entries = np.bincount(first, minlength=width).astype(np.int64)
    entries[0] = 0  # the initial units did not enter during the window
    exits = np.bincount(last, minlength=width).astype(np.int64)
    exits[width - 1] = 0  # the units still there at the end have not left
    return EntryExitCohortsData(
        positions=np.arange(low, high + 1, dtype=np.int64),
        cohorts=(cohorts + low).astype(np.int64),
        size=size,
        share=share,
        entries=entries,
        exits=exits,
        n_units=int(present.shape[0]),
    )
