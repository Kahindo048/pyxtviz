"""Overall, between and within correlations of the variables of a panel (shared by the figures).

The same numbers as ``PanelData.xtcorr`` of ``pyxtpanel`` (and, for the three kinds, Stata's
``correlate`` after ``xtdata``), computed here from the arrays so that the figures need only the
extension protocol.  Each pair of variables uses the rows where **both** are observed.

* ``overall``: Pearson correlation of the pair's observations;
* ``within``: correlation of the deviations from each unit's mean, the means taken over the pair's
  rows;
* ``between``: correlation of the unit means over the pair's rows, one point per unit.

A correlation is ``NaN`` with fewer than two points or when a sample is constant (up to rounding).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np

if TYPE_CHECKING:
    from pyxtpanel.extend import FloatArray, IntArray

__all__ = ["KINDS", "RELATIVE_ZERO", "Correlations", "correlation_matrices", "pearson"]

#: The three correlations, in the order they are drawn.
KINDS: Final = ("overall", "between", "within")

#: A sample whose deviations are below this fraction of its own scale is constant up to rounding.
RELATIVE_ZERO: Final = 1e-12


@dataclass(frozen=True)
class Correlations:
    """The correlation matrices of a set of variables.

    Attributes
    ----------
    names
        The variables.
    corr
        ``{kind: (k, k) matrix}`` for ``"overall"``, ``"between"`` and ``"within"``; ``NaN`` where
        undefined.  The diagonal is 1 when the variable varies (for ``within``, within units).
    n
        ``{kind: (k, k) matrix}`` points behind each correlation: observations for ``overall`` and
        ``within``, units for ``between``.
    """

    names: tuple[str, ...]
    corr: dict[str, FloatArray]
    n: dict[str, FloatArray]


def pearson(a: FloatArray, b: FloatArray, scale: tuple[float, float] | None = None) -> float:
    """Pearson correlation of two samples, ``NaN`` for fewer than two points or a constant sample.

    Parameters
    ----------
    a, b
        The two samples, of the same length.
    scale
        Scale (largest absolute value) of each variable before its means were removed; by default
        that of the samples themselves.

    Returns
    -------
    float
        The correlation.
    """
    if a.size < 2:
        return float("nan")
    scale_a, scale_b = scale or (float(np.max(np.abs(a))), float(np.max(np.abs(b))))
    da, db = a - a.mean(), b - b.mean()
    ss_a, ss_b = float(np.sum(da**2)), float(np.sum(db**2))
    if (
        ss_a <= a.size * (RELATIVE_ZERO * scale_a) ** 2
        or ss_b <= a.size * (RELATIVE_ZERO * scale_b) ** 2
    ):
        return float("nan")
    return float(np.sum(da * db) / np.sqrt(ss_a * ss_b))


def _unit_means(unit: IntArray, n_units: int, x: FloatArray) -> tuple[FloatArray, np.ndarray]:
    size = np.bincount(unit, minlength=n_units)
    total = np.bincount(unit, weights=x, minlength=n_units)
    return total / np.maximum(size, 1), size > 0


def correlation_matrices(
    names: tuple[str, ...], values: FloatArray, unit: IntArray, n_units: int
) -> Correlations:
    """Compute the overall, between and within correlation matrices.

    Parameters
    ----------
    names
        The variables, one per column of ``values``.
    values
        ``(n_obs, k)`` values, ``NaN`` where missing.
    unit
        Unit code of each row.
    n_units
        Number of units.

    Returns
    -------
    Correlations
        The matrices and the number of points behind each entry.
    """
    k = len(names)
    corr = {kind: np.full((k, k), np.nan) for kind in KINDS}
    count = {kind: np.zeros((k, k)) for kind in KINDS}
    for i in range(k):
        for j in range(i, k):
            a, b = values[:, i], values[:, j]
            both = ~np.isnan(a) & ~np.isnan(b)
            a, b, u = a[both], b[both], unit[both]
            raw = (float(np.max(np.abs(a))), float(np.max(np.abs(b)))) if a.size else (0.0, 0.0)
            mean_a, present = _unit_means(u, n_units, a)
            mean_b, _ = _unit_means(u, n_units, b)
            found = {
                "overall": (pearson(a, b), int(a.size)),
                "between": (pearson(mean_a[present], mean_b[present], raw), int(present.sum())),
                "within": (pearson(a - mean_a[u], b - mean_b[u], raw), int(a.size)),
            }
            for kind, (r, n) in found.items():
                corr[kind][i, j] = corr[kind][j, i] = r
                count[kind][i, j] = count[kind][j, i] = n
    return Correlations(names=names, corr=corr, n=count)
