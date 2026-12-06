"""Correlations between the units of a panel, pair by pair (shared by the figures of dependence).

Each pair of units uses the periods in which **both** are observed (the definition of the Pesaran
CD test of ``pyxtpanel``): the correlation of the two series over those common periods, and how
many they are.  A pair with fewer than ``min_overlap`` common periods, or in which one of the two
series is constant over them, has no correlation (``NaN``).

The matrices are computed with a few products of matrices (``O(N^2 T)``), not by looping over the
pairs; the series are first centred and scaled by their own mean and standard deviation, which does
not change a correlation but keeps the products accurate when the level of a series is large
against its variation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from pyxtpanel.extend import FloatArray, IntArray

__all__ = ["MIN_OVERLAP", "CrossSectionDependence", "cross_section_dependence", "wide_matrix"]

#: Common periods a pair needs to have a correlation (the default of ``pesaran_cd``).
MIN_OVERLAP = 3

#: A standardised series whose variance over the common periods is below this is constant.
_CONSTANT = 1e-12


def wide_matrix(
    unit_of_row: IntArray,
    time_index: IntArray,
    values: FloatArray,
    rows: np.ndarray,
    n_units: int,
) -> FloatArray:
    """Return the values of a variable as a matrix of one row per unit and one column per period.

    Parameters
    ----------
    unit_of_row, time_index
        ``PanelArrays.unit_of_row`` and ``PanelArrays.time_index``.
    values
        ``(n_obs,)`` values of the variable (``NaN`` where missing).
    rows
        ``(n_obs,)`` boolean: the rows to use (for example the time window).
    n_units
        Number of units of the panel.

    Returns
    -------
    numpy.ndarray
        ``(n_units, n_periods)``, ``NaN`` where the unit is not observed or the value missing;
        the columns run from the first period used to the last.
    """
    period = time_index[rows]
    low = int(np.min(period))
    wide = np.full((n_units, int(np.max(period)) - low + 1), np.nan)
    wide[unit_of_row[rows], period - low] = values[rows]
    return wide


@dataclass(frozen=True)
class CrossSectionDependence:
    """The correlations between units and the statistic that sums them up.

    Attributes
    ----------
    corr
        ``(n, n)`` correlation of each pair over its common periods; the diagonal is 1 for a unit
        that varies and ``NaN`` for one that does not; ``NaN`` where a pair has no correlation.
    overlap
        ``(n, n)`` common periods of each pair; the diagonal holds the unit's own number of periods.
    min_overlap
        Common periods a pair needs to count.
    n_pairs
        Pairs with a correlation (each pair once).
    average, average_abs
        Mean of the correlations of the pairs and mean of their absolute values (``NaN`` with no
        pair).
    cd
        Pesaran's statistic ``sum(sqrt(T_ij) * rho_ij) / sqrt(P)`` over the ``P`` pairs that have
        a correlation: ``sqrt(2 / (N (N - 1)))`` of the paper when every pair has one (what the
        test of ``pyxtpanel`` gives, which refuses a panel in which a pair has too few common
        periods); approximately standard normal when the units are independent (``NaN`` with no
        pair).
    pvalue
        Two-sided p-value of ``cd`` against the standard normal.
    """

    corr: FloatArray
    overlap: IntArray
    min_overlap: int
    n_pairs: int
    average: float
    average_abs: float
    cd: float
    pvalue: float


def cross_section_dependence(
    wide: FloatArray, min_overlap: int = MIN_OVERLAP
) -> CrossSectionDependence:
    """Correlate every pair of units over its common periods and compute the CD statistic.

    Parameters
    ----------
    wide
        ``(n_units, n_periods)`` matrix of the variable (see :func:`wide_matrix`).
    min_overlap
        Common periods a pair needs to have a correlation (at least 2).

    Returns
    -------
    CrossSectionDependence
        The matrices and the summary.
    """
    n = wide.shape[0]
    seen = np.isfinite(wide)
    count = seen.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(
            count > 0, np.where(seen, wide, 0.0).sum(axis=1) / np.maximum(count, 1), 0.0
        )
        spread = np.sqrt(
            np.where(seen, (wide - mean[:, None]) ** 2, 0.0).sum(axis=1) / np.maximum(count, 1)
        )
        constant = spread <= _CONSTANT * np.maximum(
            np.where(seen, np.abs(wide), 0.0).max(axis=1), 1e-300
        )
        z = np.where(seen & ~constant[:, None], (wide - mean[:, None]) / spread[:, None], np.nan)
    ok = np.isfinite(z)
    mask = ok.astype(float)
    x = np.where(ok, z, 0.0)
    overlap = (mask @ mask.T).astype(np.int64)
    sx = x @ mask.T  # sum of the row unit's values over the periods it shares with the column unit
    sxx = (x * x) @ mask.T
    sxy = x @ x.T
    with np.errstate(invalid="ignore", divide="ignore"):
        n_common = overlap.astype(float)
        mean_x, mean_y = sx / n_common, sx.T / n_common
        var_x = sxx / n_common - mean_x**2
        var_y = sxx.T / n_common - mean_y**2
        rho = (sxy / n_common - mean_x * mean_y) / np.sqrt(var_x * var_y)
        rho = np.where(
            (overlap >= max(min_overlap, 2)) & (var_x > _CONSTANT) & (var_y > _CONSTANT),
            np.clip(rho, -1.0, 1.0),
            np.nan,
        )
    rho = (rho + rho.T) / 2  # exactly symmetric (the two triangles differ by rounding)
    upper = np.triu_indices(n, 1)
    pairs = rho[upper]
    used = np.isfinite(pairs)
    n_pairs = int(used.sum())
    if n_pairs:
        found = pairs[used]
        weight = np.sqrt(overlap[upper][used].astype(float))
        average, average_abs = float(found.mean()), float(np.abs(found).mean())
        cd = float(np.sum(weight * found) / math.sqrt(n_pairs))
        pvalue = math.erfc(abs(cd) / math.sqrt(2.0))
    else:
        average = average_abs = cd = pvalue = float("nan")
    diagonal = np.where(ok.any(axis=1), 1.0, np.nan)
    rho[np.diag_indices(n)] = diagonal
    return CrossSectionDependence(
        corr=rho,
        overlap=overlap,
        min_overlap=max(min_overlap, 2),
        n_pairs=n_pairs,
        average=average,
        average_abs=average_abs,
        cd=cd,
        pvalue=pvalue,
    )
