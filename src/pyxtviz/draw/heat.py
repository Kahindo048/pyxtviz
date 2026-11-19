"""Maps of a grid (units by periods): a colour for each cell, however large the grid is."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from pyxtviz.data._summaries import ReducedGrid, reduce_grid

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.image import AxesImage
    from numpy.typing import NDArray

#: A map shows at most this many rows (about a screen's pixels at 300 dpi on a page).
MAX_ROWS = 1_000

#: A map shows at most this many columns.
MAX_COLUMNS = 1_000

__all__ = ["MAX_COLUMNS", "MAX_ROWS", "draw_heat"]


def draw_heat(
    ax: Axes,
    grid: NDArray[np.floating],
    *,
    cmap: Any,
    vmin: float | None = None,
    vmax: float | None = None,
    bad: str | None = None,
    max_rows: int = MAX_ROWS,
    max_columns: int = MAX_COLUMNS,
    how: Literal["mean", "min", "max"] = "mean",
) -> tuple[AxesImage, ReducedGrid]:
    """Draw a grid as an image, summarising blocks of rows or columns when there are too many.

    Both axes stay in units of the original grid (``0`` to ``n_rows - 1`` and ``0`` to
    ``n_columns - 1``) whatever the summary, so that ticks and labels written by the caller are
    still true.  ``NaN`` cells take the colour ``bad`` (absent or missing cells).

    Parameters
    ----------
    ax
        Axes to draw on.
    grid
        Two-dimensional array, units by periods.
    cmap
        A matplotlib colour map (name or object).
    vmin, vmax
        Limits of the colour scale (default: the extremes of the grid).
    bad
        Colour of the ``NaN`` cells (default: left transparent).
    max_rows, max_columns
        Most rows and columns drawn; more are summarised in blocks (see ``reduce_grid``).
    how
        ``"mean"``, ``"min"`` or ``"max"``: how a block of cells is summarised.

    Returns
    -------
    tuple
        The image, and the ``ReducedGrid`` that was drawn (its ``reduced`` is true when rows were
        summarised, so that the figure can say so).
    """
    import matplotlib

    cells = np.asarray(grid, dtype=float)
    reduced = reduce_grid(cells, max_rows, max_columns, how)
    colours = matplotlib.colormaps[cmap].copy() if isinstance(cmap, str) else cmap.copy()
    if bad is not None:
        colours = colours.with_extremes(bad=bad)
    image = ax.imshow(
        np.ma.masked_invalid(reduced.values),
        aspect="auto",
        interpolation="nearest",
        cmap=colours,
        vmin=vmin,
        vmax=vmax,
        extent=(-0.5, reduced.n_columns - 0.5, reduced.n_rows - 0.5, -0.5),
    )
    return image, reduced
