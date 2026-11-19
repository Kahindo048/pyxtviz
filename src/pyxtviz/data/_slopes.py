"""Least-squares lines of ``y`` on ``x``, one per unit, for the whole panel at once (layer 3).

The sums of each unit (count, ``x``, ``y``, squares and products) are taken with ``bincount``, so
that a panel of 100 000 units costs a handful of passes over the rows, not a loop over the units.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
from pyxtpanel.extend import FloatArray, IntArray

__all__ = ["MIN_OBS", "UnitLines", "ols_line", "unit_lines"]

#: Observations a unit needs to have a slope of its own.
MIN_OBS: Final = 4


@dataclass(frozen=True)
class UnitLines:
    """The line of each unit.

    Attributes
    ----------
    n
        Rows of each unit where both variables are observed.
    slope, intercept
        Least-squares line of ``y`` on ``x`` of each unit (``NaN`` where the unit has fewer than
        ``min_obs`` rows or its ``x`` does not vary).
    mean_x, mean_y
        Mean of each variable in each unit (``NaN`` for a unit with no row).
    sxx, sxy
        Centred sums of squares of ``x`` and of products of each unit.
    """

    n: IntArray
    slope: FloatArray
    intercept: FloatArray
    mean_x: FloatArray
    mean_y: FloatArray
    sxx: FloatArray
    sxy: FloatArray

    @property
    def valid(self) -> np.ndarray:
        """Whether each unit has a slope."""
        ok: np.ndarray = np.isfinite(self.slope)
        return ok


def unit_lines(
    x: FloatArray,
    y: FloatArray,
    unit_of_row: IntArray,
    n_units: int,
    *,
    min_obs: int = MIN_OBS,
) -> UnitLines:
    """Fit ``y = a + b x`` in each unit, over the rows where both variables are observed.

    Parameters
    ----------
    x, y
        The two variables on every row (``NaN`` where missing).
    unit_of_row
        Unit code of each row.
    n_units
        Number of units.
    min_obs
        Rows a unit needs to get a slope.

    Returns
    -------
    UnitLines
        The line of each unit.
    """
    both = ~np.isnan(x) & ~np.isnan(y)
    unit, xs, ys = unit_of_row[both], x[both], y[both]
    n = np.bincount(unit, minlength=n_units)
    safe = np.maximum(n, 1)
    mean_x = np.bincount(unit, weights=xs, minlength=n_units) / safe
    mean_y = np.bincount(unit, weights=ys, minlength=n_units) / safe
    dx, dy = xs - mean_x[unit], ys - mean_y[unit]
    sxx = np.bincount(unit, weights=dx * dx, minlength=n_units)
    sxy = np.bincount(unit, weights=dx * dy, minlength=n_units)
    scale = np.maximum(np.abs(mean_x), 1.0) ** 2 * 1e-24  # no variation, up to rounding
    ok = (n >= min_obs) & (sxx > scale)
    slope = np.full(n_units, np.nan)
    slope[ok] = sxy[ok] / sxx[ok]
    intercept = np.where(ok, mean_y - slope * mean_x, np.nan)
    empty = n == 0
    return UnitLines(
        n=n.astype(np.int64),
        slope=slope,
        intercept=intercept,
        mean_x=np.where(empty, np.nan, mean_x),
        mean_y=np.where(empty, np.nan, mean_y),
        sxx=sxx,
        sxy=sxy,
    )


def ols_line(x: FloatArray, y: FloatArray) -> tuple[float, float, float, float]:
    """Fit ``y = a + b x`` by least squares and give the standard error of the slope.

    Parameters
    ----------
    x, y
        The points (no ``NaN``).

    Returns
    -------
    tuple
        ``(slope, intercept, standard_error, n)``; ``NaN`` for the first three when ``x`` does not
        vary or there are fewer than three points.
    """
    n = x.size
    if n < 3:
        return float("nan"), float("nan"), float("nan"), float(n)
    dx = x - x.mean()
    sxx = float(np.sum(dx * dx))
    if not sxx > 0:
        return float("nan"), float("nan"), float("nan"), float(n)
    slope = float(np.sum(dx * (y - y.mean())) / sxx)
    intercept = float(y.mean() - slope * x.mean())
    resid = y - intercept - slope * x
    s2 = float(np.sum(resid * resid) / (n - 2))
    return slope, intercept, float(np.sqrt(s2 / sxx)), float(n)
