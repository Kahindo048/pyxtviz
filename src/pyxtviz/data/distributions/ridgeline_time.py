"""``pyxtviz.data.ridgeline_time``: how the distribution of a variable changes, period by period.

The density of the values of each period (Gaussian kernel, one bandwidth for all the periods: that
of Silverman's rule on all the values, so that the ridges differ by the data and not by the
smoothing) on one grid.  At most ``MAX_RIDGES`` periods are drawn, evenly spread over the periods
that have at least ``MIN_OBS`` values; the periods with fewer are left out and counted.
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
from pyxtviz.data._density import density, grid_for, silverman
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_RIDGES", "MIN_OBS", "RidgelineTimeData", "ridgeline_time"]

register_messages(
    "viz",
    {
        "viz.option.ridge_sparse": {
            "en": "no period has {n} values of {name!r}: a density needs at least that many.",
            "fr": "aucune période n'a {n} valeurs de {name!r} : une densité en demande au moins "
            "autant.",
        },
    },
)

#: Periods drawn at most.
MAX_RIDGES: Final = 14

#: Values a period needs to have a density.
MIN_OBS: Final = 5


@dataclass(frozen=True)
class RidgelineTimeData(Result):
    """What ``ridgeline_time`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period drawn, in order.
    grid
        The values the densities are evaluated at.
    density
        ``(n_periods, n_grid)`` density of each period.
    median
        Median of each period.
    n_obs
        Values of each period.
    bandwidth
        The bandwidth used for every period.
    n_sparse
        Periods with fewer than ``MIN_OBS`` values, which are not drawn.
    n_periods
        Periods of the window that have at least ``MIN_OBS`` values (before keeping ``MAX_RIDGES``).
    """

    variable: str
    automatic: bool
    positions: IntArray
    grid: FloatArray
    density: FloatArray
    median: FloatArray
    n_obs: IntArray
    bandwidth: float
    n_sparse: int
    n_periods: int

    def to_frame(self) -> pd.DataFrame:
        """Return the densities as a table.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``), one column per grid value.
        """
        import pandas as pd

        return pd.DataFrame(
            self.density,
            index=pd.Index(self.positions, name="position"),
            columns=pd.Index(self.grid, name="value"),
        )


def ridgeline_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> RidgelineTimeData:
    """Estimate the density of a variable in each period.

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
    RidgelineTimeData
        The densities.

    Raises
    ------
    VizError
        If no variable can be chosen, the time window holds no observation, or no period has
        ``MIN_OBS`` values.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    period, value = arrays.time_index[keep], y[keep]
    periods, code = np.unique(period, return_inverse=True)
    counts = np.bincount(code, minlength=periods.size)
    enough = np.flatnonzero(counts >= MIN_OBS)
    if enough.size == 0:
        key = "viz.option.ridge_sparse"
        raise VizError(message(key, lang, name=found.names("variable")[0], n=MIN_OBS), key=key)
    shown = (
        enough
        if enough.size <= MAX_RIDGES
        else enough[np.round(np.linspace(0, enough.size - 1, MAX_RIDGES)).astype(np.int64)]
    )
    bandwidth = silverman(value)
    grid = grid_for(value, bandwidth)
    rows = np.empty((shown.size, grid.size))
    medians = np.empty(shown.size)
    for i, g in enumerate(shown):
        sample = value[code == g]
        rows[i] = density(sample, grid, bandwidth)
        medians[i] = float(np.median(sample))
    return RidgelineTimeData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        positions=periods[shown].astype(np.int64),
        grid=grid,
        density=rows,
        median=medians,
        n_obs=counts[shown].astype(np.int64),
        bandwidth=bandwidth,
        n_sparse=int(periods.size - enough.size),
        n_periods=int(enough.size),
    )
