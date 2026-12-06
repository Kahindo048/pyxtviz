"""Summaries shared by the figures: quantiles and intervals by period, and big grids made smaller.

Pure ``numpy`` functions, no matplotlib: the figures that draw a band (an uncertainty band, a
spread between quantiles) or a map of a very large grid call these, and the tests compare them to
``numpy`` and to hand-computed values.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist
from typing import TYPE_CHECKING, Literal

import numpy as np

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyxtpanel.extend import FloatArray, IntArray

__all__ = ["ReducedGrid", "period_mean_interval", "period_quantiles", "reduce_grid"]


def _by_period(
    positions: IntArray, values: FloatArray, mask: np.ndarray | None
) -> tuple[IntArray, list[FloatArray]]:
    """Split the observed values by period: the sorted periods and the values of each."""
    if mask is not None:
        positions, values = positions[mask], values[mask]
    periods, code = np.unique(positions, return_inverse=True)
    order = np.argsort(code, kind="stable")
    bounds = np.concatenate(([0], np.cumsum(np.bincount(code, minlength=periods.size))))
    ordered = values[order]
    groups = [ordered[bounds[i] : bounds[i + 1]] for i in range(periods.size)]
    return periods, [g[~np.isnan(g)] for g in groups]


def period_quantiles(
    positions: IntArray,
    values: FloatArray,
    probs: Sequence[float] = (0.25, 0.5, 0.75),
    mask: np.ndarray | None = None,
) -> tuple[IntArray, FloatArray]:
    """Quantiles of the observed values in each observed period (linear interpolation).

    Parameters
    ----------
    positions
        Calendar position of each row.
    values
        The variable on each row (``NaN`` where missing: not counted).
    probs
        Probabilities between 0 and 1 (default: the quartiles).
    mask
        Rows to use (default: all).

    Returns
    -------
    tuple
        The periods (sorted positions) and an array of shape ``(n_periods, len(probs))`` with the
        quantiles (``NaN`` in a period where no value was observed).

    Raises
    ------
    ValueError
        If a probability is outside 0 to 1.
    """
    probs = tuple(float(p) for p in probs)
    if any(not 0.0 <= p <= 1.0 for p in probs):
        raise ValueError("probabilities must be between 0 and 1")
    periods, groups = _by_period(positions, values, mask)
    result = np.full((periods.size, len(probs)), np.nan)
    for i, group in enumerate(groups):
        if group.size:
            result[i] = np.quantile(group, probs)
    return periods, result


def period_mean_interval(
    positions: IntArray,
    values: FloatArray,
    level: float = 0.95,
    mask: np.ndarray | None = None,
) -> tuple[IntArray, FloatArray, FloatArray, FloatArray]:
    """Mean of each period with a normal-approximation interval for the mean.

    The interval is ``mean ± z * s / sqrt(n)`` with ``s`` the standard deviation (``n - 1``) of
    the observed values of the period and ``z`` the normal quantile of ``level``.  It describes
    how well the mean of the period is known; it is not a prediction interval.

    Parameters
    ----------
    positions
        Calendar position of each row.
    values
        The variable on each row (``NaN`` where missing: not counted).
    level
        Coverage between 0 and 1 (excluded), 0.95 by default.
    mask
        Rows to use (default: all).

    Returns
    -------
    tuple
        The periods, the means, the lower and the upper bounds.  A period with no value has
        ``NaN`` everywhere; a period with one value has a mean but ``NaN`` bounds.

    Raises
    ------
    ValueError
        If ``level`` is not strictly between 0 and 1.
    """
    if not 0.0 < level < 1.0:
        raise ValueError("level must be strictly between 0 and 1")
    z = NormalDist().inv_cdf(0.5 + level / 2)
    periods, groups = _by_period(positions, values, mask)
    mean, low, high = (np.full(periods.size, np.nan) for _ in range(3))
    for i, group in enumerate(groups):
        if group.size:
            mean[i] = group.mean()
        if group.size > 1:
            half = z * group.std(ddof=1) / np.sqrt(group.size)
            low[i], high[i] = mean[i] - half, mean[i] + half
    return periods, mean, low, high


@dataclass(frozen=True)
class ReducedGrid:
    """A grid made smaller by summarising blocks of rows and of columns.

    Attributes
    ----------
    values
        The smaller grid.
    row_block
        Number of rows of the original grid in each row of ``values`` (the last may hold fewer).
    column_block
        Number of columns of the original grid in each column of ``values``.
    n_rows
        Rows of the original grid.
    n_columns
        Columns of the original grid.
    """

    values: FloatArray
    row_block: int
    column_block: int
    n_rows: int
    n_columns: int

    @property
    def reduced(self) -> bool:
        """Whether anything was summarised."""
        return self.row_block > 1 or self.column_block > 1


def _blocks(grid: FloatArray, row_block: int, column_block: int, ufunc: np.ufunc) -> FloatArray:
    """Reduce the blocks of rows, then of columns, with a ufunc (``add``, ``fmax``, ``fmin``)."""
    out = grid
    for axis, size in ((0, row_block), (1, column_block)):
        if size > 1:
            out = ufunc.reduceat(out, np.arange(0, out.shape[axis], size), axis=axis)
    return out


def reduce_grid(
    grid: FloatArray,
    max_rows: int,
    max_columns: int,
    how: Literal["mean", "min", "max"] = "mean",
) -> ReducedGrid:
    """Summarise blocks of rows and columns so that the grid has at most the given size.

    A map of 100 000 units cannot show more rows than the screen has pixels; summarising blocks of
    neighbouring rows keeps the whole picture instead of dropping units.  ``NaN`` (missing or
    absent cells) is ignored by the summary: a block is ``NaN`` only if all its cells are.

    Parameters
    ----------
    grid
        Two-dimensional array (units by periods).
    max_rows
        Most rows wanted (at least 1).
    max_columns
        Most columns wanted (at least 1).
    how
        ``"mean"`` (default), ``"min"`` or ``"max"`` of the observed cells of a block.

    Returns
    -------
    ReducedGrid
        The smaller grid and the size of the blocks (1 when nothing had to be summarised).

    Raises
    ------
    ValueError
        If the grid is not two-dimensional, a maximum is below 1, or ``how`` is unknown.
    """
    if grid.ndim != 2:
        raise ValueError("the grid must be two-dimensional")
    if max_rows < 1 or max_columns < 1:
        raise ValueError("max_rows and max_columns must be at least 1")
    if how not in ("mean", "min", "max"):
        raise ValueError(f"how must be 'mean', 'min' or 'max', not {how!r}")
    n_rows, n_columns = grid.shape
    row_block = max(1, -(-n_rows // max_rows))
    column_block = max(1, -(-n_columns // max_columns))
    if how == "mean":  # sum of the observed cells over their count: exact with missing cells
        seen = ~np.isnan(grid)
        total = _blocks(np.where(seen, grid, 0.0), row_block, column_block, np.add)
        count = _blocks(seen.astype(float), row_block, column_block, np.add)
        with np.errstate(invalid="ignore", divide="ignore"):
            values = np.where(count > 0, total / count, np.nan)
    else:
        values = _blocks(grid, row_block, column_block, np.fmax if how == "max" else np.fmin)
    return ReducedGrid(values, row_block, column_block, n_rows, n_columns)
