"""Units by periods grids, from the rows of a panel (layer 3).

Many figures need the values of a variable laid out as a table of units (rows) by calendar periods
(columns), with ``NaN`` where a unit is not observed.  :func:`unit_period_grid` builds it for
some units, and :func:`period_positions` gives the periods of a window.  Cells are filled in one
pass over the rows, whatever the size of the panel.
"""

from __future__ import annotations

import numpy as np
from pyxtpanel.extend import FloatArray, IntArray

__all__ = ["period_positions", "unit_period_grid"]


def period_positions(time_index: IntArray, mask: np.ndarray) -> IntArray:
    """Return every calendar position from the first to the last observed in the rows kept.

    Parameters
    ----------
    time_index
        Calendar position of each row.
    mask
        The rows kept (not empty).

    Returns
    -------
    numpy.ndarray
        Consecutive positions, including the ones with no row.
    """
    kept = time_index[mask]
    return np.arange(int(kept.min()), int(kept.max()) + 1, dtype=np.int64)


def unit_period_grid(
    values: FloatArray,
    unit_of_row: IntArray,
    time_index: IntArray,
    mask: np.ndarray,
    units: IntArray,
    positions: IntArray,
) -> FloatArray:
    """Lay the values of some units out by period.

    Parameters
    ----------
    values
        The variable on each row (``NaN`` where missing).
    unit_of_row, time_index
        Unit code and calendar position of each row.
    mask
        The rows kept (the time window).
    units
        Codes of the units to put in the rows of the grid, in that order (distinct).
    positions
        Consecutive calendar positions of the columns.

    Returns
    -------
    numpy.ndarray
        ``(len(units), len(positions))``, ``NaN`` where a unit has no value in a period.
    """
    row_of_unit = np.full(
        int(np.max(unit_of_row)) + 1 if unit_of_row.size else 0, -1, dtype=np.int64
    )
    row_of_unit[units] = np.arange(units.size)
    keep = mask & (row_of_unit[unit_of_row] >= 0)
    grid = np.full((units.size, positions.size), np.nan)
    grid[row_of_unit[unit_of_row[keep]], time_index[keep] - int(positions[0])] = values[keep]
    return grid
