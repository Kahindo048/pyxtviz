"""``pyxtviz.data.violin_by_period``: the distribution of a variable in each period.

For every observed period, the quartiles and the extremes of the values (computed on all of them)
and a Gaussian kernel density (Scott's bandwidth, ``scipy.stats.gaussian_kde``) of the values, on
a grid common to all the periods and cut at the extremes of the period, so that nothing is drawn
where nothing was observed.  A period with more than ``MAX_KDE`` values has its density estimated
on a reproducible random sample of that size (the quartiles still use every value); a period with
one value, or the same value everywhere, has no density.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["GRID_POINTS", "MAX_KDE", "ViolinByPeriodData", "violin_by_period"]

#: Points of the common grid on which the densities are evaluated.
GRID_POINTS: Final = 128

#: Most values a density is estimated from (a larger period is sampled, seed 0).
MAX_KDE: Final = 5_000


@dataclass(frozen=True)
class ViolinByPeriodData(Result):
    """What ``violin_by_period`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period that has a value.
    grid
        The values at which the densities are evaluated (increasing).
    density
        ``(n_periods, len(grid))`` estimated density of each period, ``NaN`` outside the extremes
        of the period and for a period without a density.
    n_obs
        Values of each period.
    minimum, q1, median, q3, maximum
        Extremes and quartiles of each period (linear interpolation, as ``numpy``).
    """

    variable: str
    automatic: bool
    positions: IntArray
    grid: FloatArray
    density: FloatArray
    n_obs: IntArray
    minimum: FloatArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    maximum: FloatArray

    def to_frame(self) -> pd.DataFrame:
        """Return the summary of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``n_obs``, ``min``, ``q1``, ``median``,
            ``q3`` and ``max``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "min": self.minimum,
                "q1": self.q1,
                "median": self.median,
                "q3": self.q3,
                "max": self.maximum,
            },
            index=pd.Index(self.positions, name="position"),
        )


def _density(sample: FloatArray, grid: FloatArray) -> FloatArray | None:
    """Evaluate the Gaussian kernel density of ``sample`` on ``grid`` inside its own range."""
    if sample.size < 2 or float(np.ptp(sample)) == 0.0:
        return None
    from scipy.stats import gaussian_kde

    try:
        values: FloatArray = gaussian_kde(sample)(grid)
    except np.linalg.LinAlgError:  # a sample too degenerate for a bandwidth
        return None
    inside = (grid >= np.min(sample)) & (grid <= np.max(sample))
    return np.where(inside, values, np.nan)


def violin_by_period(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> ViolinByPeriodData:
    """Compute the distribution of a variable in each period.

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
    ViolinByPeriodData
        The densities and the quartiles of each period.

    Raises
    ------
    VizError
        If no variable can be chosen, or the window holds no observation or no value.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    x = arrays.values[:, 0]
    keep = window.mask & ~np.isnan(x)
    values, period = x[keep], arrays.time_index[keep]
    if values.size == 0:
        key = "viz.option.variable_empty"
        raise VizError(message(key, lang, name=found.names("variable")[0]), key=key)
    periods, code = np.unique(period, return_inverse=True)
    order = np.argsort(code, kind="stable")
    bounds = np.concatenate(([0], np.cumsum(np.bincount(code, minlength=periods.size))))
    ordered = values[order]
    low, high = float(np.min(values)), float(np.max(values))
    margin = 0.05 * (high - low) if high > low else 0.5
    grid = np.linspace(low - margin, high + margin, GRID_POINTS)
    rng = np.random.default_rng(0)
    n = periods.size
    density = np.full((n, GRID_POINTS), np.nan)
    quartiles = np.empty((n, 5))
    for i in range(n):
        sample = ordered[bounds[i] : bounds[i + 1]]
        quartiles[i] = np.quantile(sample, [0.0, 0.25, 0.5, 0.75, 1.0])
        used = sample if sample.size <= MAX_KDE else rng.choice(sample, MAX_KDE, replace=False)
        estimate = _density(used, grid)
        if estimate is not None:
            density[i] = estimate
    return ViolinByPeriodData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        positions=periods.astype(np.int64),
        grid=grid,
        density=density,
        n_obs=np.diff(bounds).astype(np.int64),
        minimum=quartiles[:, 0],
        q1=quartiles[:, 1],
        median=quartiles[:, 2],
        q3=quartiles[:, 3],
        maximum=quartiles[:, 4],
    )
