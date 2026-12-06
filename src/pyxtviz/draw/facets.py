"""Small multiples: a grid of panels that share their axes, with the spare ones hidden."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure, SubFigure

__all__ = ["grid_shape", "small_multiples"]


def grid_shape(n: int, *, max_columns: int = 4) -> tuple[int, int]:
    """Return ``(rows, columns)`` of a grid for ``n`` panels (at most ``max_columns`` wide).

    Parameters
    ----------
    n
        Number of panels (at least one is laid out even for ``0``).
    max_columns
        Widest grid wanted.

    Returns
    -------
    tuple of int
        Rows and columns.
    """
    columns = min(max_columns, max(1, n))
    return -(-max(1, n) // columns), columns


def small_multiples(
    fig: Figure | SubFigure, n: int, *, max_columns: int = 4
) -> tuple[list[Axes], list[Axes]]:
    """Add a grid of panels with shared axes to ``fig`` and hide the spare ones.

    Parameters
    ----------
    fig
        The figure (or subfigure) to draw on.
    n
        Number of panels needed.
    max_columns
        Widest grid wanted.

    Returns
    -------
    tuple of list
        The ``n`` panels to draw on, and all the panels of the grid (the first is the one that
        carries the axis labels).
    """
    rows, columns = grid_shape(n, max_columns=max_columns)
    grid = fig.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)
    flat = list(grid.ravel())
    for spare in flat[n:]:
        spare.set_visible(False)
    for i, ax in enumerate(flat[:n]):
        if i + columns >= n:  # nothing below: this panel carries the tick labels of its column
            ax.tick_params(labelbottom=True)
    return flat[:n], flat
