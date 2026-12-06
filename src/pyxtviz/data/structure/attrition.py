"""``pyxtviz.data.attrition``: units observed, entries and exits, and survival of the units.

The numbers are those of ``PanelData.attrition()`` of ``pyxtpanel`` (the table by period and the
Kaplan-Meier curve of the observed life of the units, where a unit still observed in the last
period is censored and not counted as an exit), put on the calendar positions the figure draws.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import FloatArray, IntArray, Lang

from pyxtviz.data._common import first_position, require_panel_data
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["AttritionData", "attrition"]


@dataclass(frozen=True)
class AttritionData(Result):
    """What ``attrition`` draws.

    Attributes
    ----------
    positions
        Calendar position of each period of the table, consecutive from the first observed one.
    active, entries, exits
        Units observed in each period, units seen for the first time, units seen for the last
        time and not in the last period.
    steps, survival, censored
        The Kaplan-Meier curve: the observed lives (in periods), the share of units still observed
        after each, and the units still observed in the last period at each (censored).
    """

    positions: IntArray
    active: IntArray
    entries: IntArray
    exits: IntArray
    steps: IntArray
    survival: FloatArray
    censored: IntArray

    @property
    def n_censored(self) -> int:
        """Units still observed in the last period (they are not counted as exits)."""
        return int(self.censored.sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the table by period.

        Returns
        -------
        pandas.DataFrame
            One row per period: ``position``, ``active``, ``entries`` and ``exits``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "position": self.positions,
                "active": self.active,
                "entries": self.entries,
                "exits": self.exits,
            }
        )


def attrition(panel: Any, *, lang: Lang | None = None) -> AttritionData:
    """Compute the units observed by period, the entries and exits, and the survival curve.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    AttritionData
        The numbers behind the figure.

    Raises
    ------
    VizError
        If ``panel`` is not a ``PanelData``.
    """
    result = require_panel_data(panel, "attrition", lang).attrition()
    table, curve = result.by_period, result.survival
    low = first_position(panel)
    return AttritionData(
        positions=np.arange(low, low + len(table), dtype=np.int64),
        active=table["active"].to_numpy(),
        entries=table["entries"].to_numpy(),
        exits=table["exits"].to_numpy(),
        steps=np.concatenate([[0], curve.index.to_numpy()]).astype(np.int64),
        survival=np.concatenate([[1.0], curve["survival"].to_numpy()]),
        censored=curve["censored"].to_numpy(),
    )
