"""``pyxtviz.data.coverage_by_group``: how many units of each group are observed, period by period.

A unit is observed in a period when the panel has a row for it then (whatever the values are).  The
units belong to the groups of a column (``by``), which must be constant within each unit; a unit
with no value of it is left out.  More than ``MAX_GROUPS`` groups are not told apart: the heaviest
are kept and the others gathered in one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_by, resolve_time
from pyxtviz.data._groups import MAX_GROUPS, PooledGroups, pool_groups
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_GROUPS", "CoverageByGroupData", "coverage_by_group"]


@dataclass(frozen=True)
class CoverageByGroupData(Result):
    """What ``coverage_by_group`` draws.

    Attributes
    ----------
    by
        The column that defines the groups.
    labels
        The value of each group drawn, ``None`` for the group that gathers the others.
    pooled
        Number of groups gathered in the last one.
    positions
        Calendar position of each period, from the first to the last of the window.
    observed
        ``(n_groups, n_periods)`` units of the group that have a row in the period.
    n_units
        ``(n_groups,)`` units of each group (observed at least once in the window).
    """

    by: str
    labels: tuple[Any, ...]
    pooled: int
    positions: IntArray
    observed: IntArray
    n_units: IntArray

    @property
    def share(self) -> np.ndarray:
        """Share of the units of each group that are observed in each period."""
        shares: np.ndarray = self.observed / self.n_units[:, None]
        return shares

    def to_frame(self) -> pd.DataFrame:
        """Return the units observed as a table.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``), one column per group.
        """
        import pandas as pd

        names = ["other" if name is None else str(name) for name in self.labels]
        return pd.DataFrame(
            self.observed.T, index=pd.Index(self.positions, name="position"), columns=names
        )


def coverage_by_group(
    panel: ExtendedPanelLike,
    *,
    by: str | None = None,
    time: Any = None,
    lang: Lang | None = None,
) -> CoverageByGroupData:
    """Count the units of each group that are observed in each period.

    Parameters
    ----------
    panel
        The declared panel.
    by
        Required: the column that defines the groups, constant within each unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CoverageByGroupData
        The units observed by group and period.

    Raises
    ------
    VizError
        If ``by`` is missing, varies within a unit, or no unit has a group in the window.
    DataError
        If ``by`` is not in the panel.
    """
    arrays = panel.arrays([])
    grouping = resolve_by(panel, arrays, by, lang=lang)
    if grouping is None or grouping.unit_codes is None:
        key = "viz.option.required"
        raise VizError(message(key, lang, option="by"), key=key)
    window = resolve_time(panel, arrays, time, lang=lang)
    unit = arrays.unit_of_row[window.mask]
    period = arrays.time_index[window.mask]
    seen_units = np.bincount(unit, minlength=arrays.n_units) > 0
    unit_group = np.where(seen_units, grouping.unit_codes, -1)
    weight = np.bincount(unit_group[unit_group >= 0], minlength=grouping.n_groups)
    pooled: PooledGroups | None = pool_groups(grouping, weight)
    if pooled is None:
        key = "viz.option.by_empty"
        raise VizError(message(key, lang, by=grouping.name), key=key)
    low, high = int(np.min(period)), int(np.max(period))
    slot = pooled.of(unit_group[unit])
    keep = slot >= 0
    observed = np.zeros((pooled.n_slots, high - low + 1), dtype=np.int64)
    np.add.at(observed, (slot[keep], period[keep] - low), 1)
    n_units = np.bincount(pooled.of(unit_group)[unit_group >= 0], minlength=pooled.n_slots)
    return CoverageByGroupData(
        by=grouping.name,
        labels=pooled.labels,
        pooled=pooled.pooled,
        positions=np.arange(low, high + 1, dtype=np.int64),
        observed=observed,
        n_units=n_units.astype(np.int64),
    )
