"""``pyxtviz.data.hazard_by_period``: the share of the units observed that enter or leave.

From the table of ``PanelData.attrition()`` of ``pyxtpanel`` (see :mod:`pyxtviz.data.attrition`):
for each period, the units observed there, the units seen for the first time (*entries*) and the
units seen for the last time (*exits*).  The rates divide them by the units observed in the same
period.

* The *entry rate* of a period is the share of the units observed that were not observed before.
  The first period has none: every unit observed there is *initial*, its entry is not observed.
* The *exit rate* (the hazard of leaving) of a period is the share of the units observed that are
  not observed after it.  The last period has none: a unit observed in it may well go on, so it is
  not an exit.

A unit with a hole in its history is not an exit at the hole: only its first and last rows count.
The pooled rates are the sums over the periods where the rate is defined.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import FloatArray, IntArray, Lang

from pyxtviz.data._results import Result
from pyxtviz.data.structure.attrition import attrition as _attrition

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["HazardByPeriodData", "hazard_by_period"]


@dataclass(frozen=True)
class HazardByPeriodData(Result):
    """What ``hazard_by_period`` draws.

    Attributes
    ----------
    positions
        Calendar position of each period, consecutive from the first observed one.
    active, entries, exits
        Units observed in each period, units seen for the first time, units seen for the last time.
    entry_rate, exit_rate
        ``entries / active`` and ``exits / active``; ``NaN`` for the entry rate of the first period
        and the exit rate of the last (and where no unit is observed).
    pooled_entry_rate, pooled_exit_rate
        Total entries over total units observed, in the periods where the rate is defined.
    n_initial
        Units observed in the first period (their entry is not observed).
    """

    positions: IntArray
    active: IntArray
    entries: IntArray
    exits: IntArray
    entry_rate: FloatArray
    exit_rate: FloatArray
    pooled_entry_rate: float
    pooled_exit_rate: float
    n_initial: int

    def to_frame(self) -> pd.DataFrame:
        """Return the table by period.

        Returns
        -------
        pandas.DataFrame
            One row per period: ``position``, ``active``, ``entries``, ``exits`` and the two rates.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "position": self.positions,
                "active": self.active,
                "entries": self.entries,
                "exits": self.exits,
                "entry_rate": self.entry_rate,
                "exit_rate": self.exit_rate,
            }
        )


def hazard_by_period(panel: object, *, lang: Lang | None = None) -> HazardByPeriodData:
    """Compute the share of the units observed that enter and leave in each period.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    HazardByPeriodData
        The counts and the rates by period.

    Raises
    ------
    VizError
        If ``panel`` is not a ``PanelData``.
    """
    table = _attrition(panel, lang=lang)
    active = table.active.astype(np.int64)
    entries = table.entries.astype(np.int64)
    exits = table.exits.astype(np.int64)
    with np.errstate(invalid="ignore", divide="ignore"):
        entry = np.where(active > 0, entries / np.maximum(active, 1), np.nan)
        leave = np.where(active > 0, exits / np.maximum(active, 1), np.nan)
    entry[0] = np.nan
    leave[-1] = np.nan
    at_entry = int(active[1:].sum())
    at_exit = int(active[:-1].sum())
    return HazardByPeriodData(
        positions=table.positions,
        active=active,
        entries=entries,
        exits=exits,
        entry_rate=entry,
        exit_rate=leave,
        pooled_entry_rate=float(entries[1:].sum()) / at_entry if at_entry else float("nan"),
        pooled_exit_rate=float(exits[:-1].sum()) / at_exit if at_exit else float("nan"),
        n_initial=int(entries[0]),
    )
