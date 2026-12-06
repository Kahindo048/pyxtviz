"""``pyxtviz.data.rank_stability``: do the units keep their rank from one period to another.

For each pair of periods, the *Spearman rank correlation* of the values of the variable over the
units observed in both (at least ``MIN_COMMON`` of them): the Pearson correlation of the ranks, ties
sharing the average rank.  1 means the units are in the same order, 0 that the order in one period
says nothing about the other, -1 that it is reversed.  At most ``MAX_PERIODS`` periods (evenly
spread over those with at least ``MIN_COMMON`` values) are compared.  The mean of the correlations
between consecutive periods summarises how fast the order changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)
from scipy.stats import rankdata

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_PERIODS", "MIN_COMMON", "RankStabilityData", "rank_stability"]

#: Periods compared at most.
MAX_PERIODS: Final = 12

#: Units two periods must share for their correlation to be computed.
MIN_COMMON: Final = 5

register_messages(
    "viz",
    {
        "viz.option.rs_few": {
            "en": "fewer than 2 periods of {name!r} have {minimum} units: there is nothing to "
            "compare.",
            "fr": "moins de 2 périodes de {name!r} ont {minimum} unités : il n'y a rien à "
            "comparer.",
        },
    },
)


@dataclass(frozen=True)
class RankStabilityData(Result):
    """What ``rank_stability`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period compared.
    rho
        ``(n_periods, n_periods)`` Spearman correlation of each pair of periods (1 on the
        diagonal; ``NaN`` where fewer than ``MIN_COMMON`` units are common).
    n_common
        ``(n_periods, n_periods)`` units observed in both periods of each pair.
    n_periods
        Periods with enough units (before keeping ``MAX_PERIODS``).
    """

    variable: str
    automatic: bool
    positions: IntArray
    rho: FloatArray
    n_common: IntArray
    n_periods: int

    @property
    def consecutive(self) -> FloatArray:
        """Correlation of each period with the next one drawn."""
        return np.diag(self.rho, k=1)

    @property
    def mean_consecutive(self) -> float:
        """Mean of the correlations between consecutive periods (those that exist)."""
        values = self.consecutive
        return float(np.nanmean(values)) if np.isfinite(values).any() else float("nan")

    def to_frame(self) -> pd.DataFrame:
        """Return the correlations between periods.

        Returns
        -------
        pandas.DataFrame
            A square table: one row and one column per period (its position).
        """
        import pandas as pd

        index = pd.Index(self.positions, name="position")
        return pd.DataFrame(self.rho, index=index, columns=index)


def rank_stability(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> RankStabilityData:
    """Compute the rank correlation of the units between pairs of periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    RankStabilityData
        The correlations between the periods.

    Raises
    ------
    VizError
        If fewer than 2 periods have enough units.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    seen = window.mask & np.isfinite(y)
    periods = np.unique(arrays.time_index[seen])
    count = np.bincount(arrays.time_index[seen])[periods]
    enough = periods[count >= MIN_COMMON]
    if enough.size < 2:
        key = "viz.option.rs_few"
        raise VizError(message(key, lang, name=name, minimum=MIN_COMMON), key=key)
    shown = (
        enough
        if enough.size <= MAX_PERIODS
        else enough[np.round(np.linspace(0, enough.size - 1, MAX_PERIODS)).astype(np.int64)]
    )
    members = np.unique(arrays.unit_of_row[seen & np.isin(arrays.time_index, shown)])
    grid = np.full((members.size, shown.size), np.nan)
    row_of_unit = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_unit[members] = np.arange(members.size)
    for j, period in enumerate(shown.tolist()):
        rows = seen & (arrays.time_index == period)
        grid[row_of_unit[arrays.unit_of_row[rows]], j] = y[rows]
    k = shown.size
    rho = np.full((k, k), np.nan)
    common = np.zeros((k, k), dtype=np.int64)
    for a in range(k):
        rho[a, a], common[a, a] = 1.0, int(np.isfinite(grid[:, a]).sum())
        for b in range(a + 1, k):
            both = np.isfinite(grid[:, a]) & np.isfinite(grid[:, b])
            common[a, b] = common[b, a] = int(both.sum())
            if both.sum() >= MIN_COMMON:
                ra, rb = rankdata(grid[both, a]), rankdata(grid[both, b])
                ca, cb = ra - ra.mean(), rb - rb.mean()
                denominator = float(np.sqrt(np.sum(ca * ca) * np.sum(cb * cb)))
                if denominator > 0:
                    rho[a, b] = rho[b, a] = float(np.sum(ca * cb) / denominator)
    return RankStabilityData(
        variable=name,
        automatic=found.automatic,
        positions=shown.astype(np.int64),
        rho=rho,
        n_common=common,
        n_periods=int(enough.size),
    )
