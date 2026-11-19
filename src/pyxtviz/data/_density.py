"""Kernel density estimates on a grid, fast on millions of values (layer 3).

A Gaussian kernel estimate evaluated on a regular grid: the values are counted in the cells of the
grid, and the counts are smoothed by the kernel (a convolution), so the cost grows with the size of
the grid and the number of values only once.  The error of the counting is of the order of the
width of a cell, a hundredth of the range or less; the estimate is compared with
``scipy.stats.gaussian_kde`` in the tests.
"""

from __future__ import annotations

from typing import Final

import numpy as np
from pyxtpanel.extend import FloatArray

__all__ = ["GRID_POINTS", "density", "grid_for", "silverman"]

#: Points of the grid a density is evaluated on.
GRID_POINTS: Final = 256


def silverman(values: FloatArray) -> float:
    """Return the bandwidth of Silverman's rule of thumb for a Gaussian kernel.

    ``0.9 * min(sd, IQR / 1.34) * n ** (-1/5)``; a sample with no spread gets 1.

    Parameters
    ----------
    values
        The sample (no ``NaN``), at least two values.

    Returns
    -------
    float
        The bandwidth, strictly positive.
    """
    n = values.size
    sd = float(np.std(values, ddof=1)) if n > 1 else 0.0
    q1, q3 = np.percentile(values, [25, 75]) if n else (0.0, 0.0)
    spread = min(sd, float(q3 - q1) / 1.34) if q3 > q1 else sd
    return 0.9 * spread * n ** (-0.2) if spread > 0 else 1.0


def grid_for(values: FloatArray, bandwidth: float, points: int = GRID_POINTS) -> FloatArray:
    """Return a regular grid that covers the values and three bandwidths beyond them.

    Parameters
    ----------
    values
        The values the density is for (no ``NaN``, at least one).
    bandwidth
        Bandwidth of the kernel.
    points
        Number of points.

    Returns
    -------
    numpy.ndarray
        Increasing grid of ``points`` values.
    """
    grid: FloatArray = np.linspace(
        float(np.min(values)) - 3 * bandwidth, float(np.max(values)) + 3 * bandwidth, points
    )
    return grid


def density(values: FloatArray, grid: FloatArray, bandwidth: float | None = None) -> FloatArray:
    """Estimate the density of a sample on a regular grid with a Gaussian kernel.

    Parameters
    ----------
    values
        The sample (no ``NaN``).
    grid
        Regular, increasing grid (at least 3 points).
    bandwidth
        Standard deviation of the kernel (default: Silverman's rule on the sample).

    Returns
    -------
    numpy.ndarray
        The density at the grid points; it integrates to about 1 over the grid when the grid covers
        the sample and three bandwidths beyond.

    Raises
    ------
    ValueError
        If the sample is empty, the grid is too short or the bandwidth is not positive.
    """
    if values.size == 0 or grid.size < 3:
        raise ValueError("need a non-empty sample and a grid of at least 3 points")
    h = silverman(values) if bandwidth is None else float(bandwidth)
    if not h > 0:
        raise ValueError("the bandwidth must be positive")
    step = float(grid[1] - grid[0])
    edges = np.concatenate([grid - step / 2, [grid[-1] + step / 2]])
    counts, _ = np.histogram(values, bins=edges)
    reach = int(np.ceil(4.0 * h / step))
    offsets = np.arange(-reach, reach + 1) * step
    kernel = np.exp(-0.5 * (offsets / h) ** 2) / (h * np.sqrt(2.0 * np.pi))
    full = np.convolve(counts, kernel, mode="full")  # longer than the grid when the kernel is
    smooth: FloatArray = full[reach : reach + grid.size] / values.size
    return smooth
