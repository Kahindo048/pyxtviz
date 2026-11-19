"""``pyxtviz.data.period_summary``: the centre and the spread of a variable in each period.

For every observed period, over all the units: the number of values, the mean, the median and the
5th, 25th, 75th and 95th percentiles (linear interpolation, as ``numpy``).  Times are calendar
positions; the figure turns them into dates or whole numbers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import TimeWindow, period_mean, resolve_time, resolve_variables
from pyxtviz.data._results import Result
from pyxtviz.data._summaries import period_quantiles

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["PROBABILITIES", "PeriodSummaryData", "period_summary"]

#: The percentiles of each period, from the lowest to the highest.
PROBABILITIES: Final = (0.05, 0.25, 0.5, 0.75, 0.95)


@dataclass(frozen=True)
class PeriodSummaryData(Result):
    """What ``period_summary`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each observed period of the window.
    n_obs
        Values of each period.
    mean
        Mean of each period (``NaN`` where a period has no value).
    p05, q1, median, q3, p95
        The percentiles of each period.
    window
        The part of the calendar drawn.
    """

    variable: str
    automatic: bool
    positions: IntArray
    n_obs: IntArray
    mean: FloatArray
    p05: FloatArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    p95: FloatArray
    window: TimeWindow

    def to_frame(self) -> pd.DataFrame:
        """Return the summary of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``n_obs``, ``mean``, ``p05``, ``q1``,
            ``median``, ``q3`` and ``p95``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "mean": self.mean,
                "p05": self.p05,
                "q1": self.q1,
                "median": self.median,
                "q3": self.q3,
                "p95": self.p95,
            },
            index=pd.Index(self.positions, name="position"),
        )


def period_summary(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> PeriodSummaryData:
    """Compute the mean, the median and the percentiles of a variable in each period.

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
    PeriodSummaryData
        The summary of each period.

    Raises
    ------
    VizError
        If no variable can be chosen, or the time window holds no observation.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    y = arrays.values[:, 0]
    window = resolve_time(panel, arrays, time, lang=lang)
    periods, bands = period_quantiles(arrays.time_index, y, PROBABILITIES, window.mask)
    _, average = period_mean(arrays.time_index, y, window.mask)  # the same periods as above
    keep = window.mask & ~np.isnan(y)
    counts = np.bincount(
        np.searchsorted(periods, arrays.time_index[keep]), minlength=periods.size
    ).astype(np.int64)
    return PeriodSummaryData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        positions=periods,
        n_obs=counts,
        mean=average,
        p05=bands[:, 0],
        q1=bands[:, 1],
        median=bands[:, 2],
        q3=bands[:, 3],
        p95=bands[:, 4],
        window=window,
    )
