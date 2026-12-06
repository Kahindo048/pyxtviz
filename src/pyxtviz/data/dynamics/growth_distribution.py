"""``pyxtviz.data.growth_distribution``: how the growth rates of the units are spread.

The growth rate of each unit over ``periods`` calendar periods, as ``pyxtpanel.PanelData.growth``
computes it (``x_t / x_{t-k} - 1``, or ``log x_t - log x_{t-k}`` with ``log=True``; missing when the
earlier value is missing or the calendar has a hole).  In each period, over the units that have a
growth rate: the 5th, 25th, 50th, 75th and 95th percentiles, and the values beyond the 5th to 95th
range (the *outliers*; at most ``MAX_OUTLIERS`` of the most extreme are kept for drawing).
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

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result
from pyxtviz.data._summaries import period_quantiles

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_OUTLIERS", "PROBABILITIES", "GrowthDistributionData", "growth_distribution"]

#: The percentiles of each period, from the lowest to the highest.
PROBABILITIES: Final = (0.05, 0.25, 0.5, 0.75, 0.95)

#: Values beyond the 5th to 95th range kept for drawing (the most extreme ones).
MAX_OUTLIERS: Final = 400

register_messages(
    "viz",
    {
        "viz.option.gd_periods": {
            "en": "periods={periods!r}: give a whole number of periods from 1 to 20.",
            "fr": "periods={periods!r} : donnez un nombre entier de périodes de 1 à 20.",
        },
        "viz.option.gd_none": {
            "en": "no growth rate of {name!r} can be computed: a unit needs two observations "
            "{periods} period(s) apart.",
            "fr": "aucun taux de croissance de {name!r} ne peut être calculé : une unité doit "
            "avoir deux observations espacées de {periods} période(s).",
        },
    },
)


@dataclass(frozen=True)
class GrowthDistributionData(Result):
    """What ``growth_distribution`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    periods, log
        The specification of the growth rate.
    positions
        Calendar position of each period that has a growth rate.
    p05, q1, median, q3, p95
        The percentiles of the growth rates of each period.
    n_obs
        Growth rates of each period.
    outlier_position, outlier_value
        The values beyond the 5th to 95th range of their period, the most extreme first, at most
        ``MAX_OUTLIERS``.
    n_outliers
        Values beyond that range, all of them.
    """

    variable: str
    automatic: bool
    periods: int
    log: bool
    positions: IntArray
    p05: FloatArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    p95: FloatArray
    n_obs: IntArray
    outlier_position: IntArray
    outlier_value: FloatArray
    n_outliers: int

    def to_frame(self) -> pd.DataFrame:
        """Return the percentiles of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``n_obs``, ``p05``, ``q1``, ``median``, ``q3``
            and ``p95``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "p05": self.p05,
                "q1": self.q1,
                "median": self.median,
                "q3": self.q3,
                "p95": self.p95,
            },
            index=pd.Index(self.positions, name="position"),
        )


def growth_distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: int = 1,
    log: bool = False,
    time: Any = None,
    lang: Lang | None = None,
) -> GrowthDistributionData:
    """Compute the percentiles of the growth rates of the units in each period.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel`` panel: the rates are those of its ``growth``).
    variable
        A column; when omitted, the first numeric variable that changes over time.
    periods
        Calendar periods the growth is measured over, from 1 to 20 (default 1).
    log
        Use the log difference instead of the relative change.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    GrowthDistributionData
        The percentiles and the outliers.

    Raises
    ------
    VizError
        If ``periods`` is not a whole number from 1 to 20, or no growth rate can be computed.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if (
        isinstance(periods, bool)
        or not isinstance(periods, (int, np.integer))
        or not (1 <= periods <= 20)
    ):
        key = "viz.option.gd_periods"
        raise VizError(message(key, lang, periods=periods), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    rate = panel.growth(name, periods=int(periods), log=bool(log)).to_numpy(dtype=float)[  # type: ignore[attr-defined]
        arrays.source_row
    ]
    rate = np.where(np.isinf(rate), np.nan, rate)  # a zero in the denominator: no rate
    keep = window.mask & np.isfinite(rate)
    if not keep.any():
        key = "viz.option.gd_none"
        raise VizError(message(key, lang, name=name, periods=int(periods)), key=key)
    positions, bands = period_quantiles(arrays.time_index, rate, PROBABILITIES, keep)
    kept_rate, kept_time = rate[keep], arrays.time_index[keep]
    where = np.searchsorted(positions, kept_time)  # every kept row is in an observed period
    counts = np.bincount(where, minlength=positions.size).astype(np.int64)
    beyond = (kept_rate < bands[where, 0]) | (kept_rate > bands[where, 4])
    order = np.argsort(-np.abs(kept_rate[beyond] - bands[where[beyond], 2]), kind="stable")
    order = order[:MAX_OUTLIERS]
    return GrowthDistributionData(
        variable=name,
        automatic=found.automatic,
        periods=int(periods),
        log=bool(log),
        positions=positions,
        p05=bands[:, 0],
        q1=bands[:, 1],
        median=bands[:, 2],
        q3=bands[:, 3],
        p95=bands[:, 4],
        n_obs=counts,
        outlier_position=kept_time[beyond][order],
        outlier_value=kept_rate[beyond][order],
        n_outliers=int(beyond.sum()),
    )
