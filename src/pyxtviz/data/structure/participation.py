"""``pyxtviz.data.participation``: who is observed in which period, units grouped by pattern.

A matrix of one row per unit and one column per period of the calendar (from the first period
observed to the last), true where the unit has an observation.  Units with the same pattern of
presence are next to each other, the most frequent pattern first.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import BoolArray, ExtendedPanelLike, IntArray, Lang

from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["ParticipationData", "participation"]


@dataclass(frozen=True)
class ParticipationData(Result):
    """What ``participation`` draws.

    Attributes
    ----------
    present
        ``(n_units, n_periods)`` boolean, rows in the order drawn (top to bottom).
    positions
        Calendar position of each column (every period from the first to the last of the panel).
    order
        Unit code of each row.
    labels
        Identifier of the unit of each row.
    n_patterns
        Distinct presence patterns.
    """

    present: BoolArray
    positions: IntArray
    order: IntArray
    labels: np.ndarray
    n_patterns: int

    @property
    def share_observed(self) -> float:
        """Share of the cells (unit, period) that are observed, between 0 and 1."""
        return float(self.present.mean()) if self.present.size else float("nan")

    def to_frame(self) -> pd.DataFrame:
        """Return the presence matrix as a table.

        Returns
        -------
        pandas.DataFrame
            One row per unit (in the order drawn), one column per calendar position, booleans.
        """
        import pandas as pd

        return pd.DataFrame(
            self.present, index=pd.Index(self.labels, name="unit"), columns=self.positions
        )


def participation(panel: ExtendedPanelLike, *, lang: Lang | None = None) -> ParticipationData:
    """Compute the presence of each unit in each calendar period, units grouped by pattern.

    The most frequent pattern comes first; within equal frequencies, patterns are ordered by
    their first observed period then lexicographically, so that the order is reproducible.

    Parameters
    ----------
    panel
        The declared panel.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ParticipationData
        The presence matrix and the order of the units.
    """
    arrays = panel.arrays([])
    low, high = int(np.min(arrays.time_index)), int(np.max(arrays.time_index))
    present = np.zeros((arrays.n_units, high - low + 1), dtype=bool)
    present[arrays.unit_of_row, arrays.time_index - low] = True
    rows, inverse, counts = np.unique(present, axis=0, return_inverse=True, return_counts=True)
    first = np.argmax(rows, axis=1)
    key = np.lexsort((*(rows[:, j] for j in range(rows.shape[1] - 1, -1, -1)), first, -counts))
    rank_of_group = np.empty(rows.shape[0], dtype=np.int64)
    rank_of_group[key] = np.arange(rows.shape[0])
    order = np.argsort(rank_of_group[inverse.ravel()], kind="stable")
    return ParticipationData(
        present=present[order],
        positions=np.arange(low, high + 1, dtype=np.int64),
        order=order.astype(np.int64),
        labels=arrays.unit_labels[order],
        n_patterns=int(rows.shape[0]),
    )
