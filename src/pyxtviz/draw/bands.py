"""Bands around a line: an uncertainty interval or a spread between two quantiles."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.collections import PolyCollection
    from matplotlib.lines import Line2D
    from numpy.typing import ArrayLike

__all__ = ["draw_band", "draw_line_with_band"]


def draw_band(
    ax: Axes,
    x: ArrayLike,
    low: ArrayLike,
    high: ArrayLike,
    *,
    color: str,
    alpha: float = 0.18,
    zorder: float = 1.5,
) -> PolyCollection:
    """Fill the area between ``low`` and ``high``; a period where either is ``NaN`` is left open.

    Parameters
    ----------
    ax
        Axes to draw on.
    x
        Horizontal positions (calendar positions, converted by the caller).
    low, high
        Bounds of the band.
    color
        Colour of the band (the same as its line, drawn faint).
    alpha
        Opacity, 0.18 by default so that a line and a grid stay visible through the band.
    zorder
        Drawing order (below the line, above the grid).

    Returns
    -------
    matplotlib.collections.PolyCollection
        The filled area.
    """
    x_values = np.asarray(x, dtype=float)
    lower, upper = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
    return ax.fill_between(
        x_values,
        lower,
        upper,
        where=np.isfinite(lower) & np.isfinite(upper),
        color=color,
        alpha=alpha,
        linewidth=0,
        zorder=zorder,
    )


def draw_line_with_band(
    ax: Axes,
    x: ArrayLike,
    centre: ArrayLike,
    low: ArrayLike,
    high: ArrayLike,
    *,
    color: str,
    linewidth: float,
    alpha: float = 0.18,
    zorder: float = 3.0,
) -> tuple[Line2D, PolyCollection]:
    """Draw a line (a mean, a median) and its band in the same colour.

    Parameters
    ----------
    ax
        Axes to draw on.
    x
        Horizontal positions.
    centre
        The line.
    low, high
        Bounds of the band.
    color
        Colour of both.
    linewidth
        Width of the line (the caller takes it from the theme).
    alpha
        Opacity of the band.
    zorder
        Drawing order of the line (the band is drawn just below it).

    Returns
    -------
    tuple
        The line and the band.
    """
    band = draw_band(ax, x, low, high, color=color, alpha=alpha, zorder=zorder - 1)
    (line,) = ax.plot(
        np.asarray(x, dtype=float),
        np.asarray(centre, dtype=float),
        color=color,
        linewidth=linewidth,
        zorder=zorder,
    )
    return line, band
