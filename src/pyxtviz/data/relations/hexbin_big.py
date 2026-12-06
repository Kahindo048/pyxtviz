"""``pyxtviz.data.hexbin_big``: a cloud of millions of points, counted in hexagonal cells.

The plane between the extremes of ``x`` and ``y`` is cut in ``gridsize`` hexagons across, in the
way ``matplotlib.axes.Axes.hexbin`` does (two interleaved lattices of rectangles; a point belongs to
the hexagon whose centre is nearest), and the points are counted in each cell.  Only the cells with
at least one point are kept.  The cost is a few passes over the rows, whatever their number.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["GRIDSIZE", "HexbinBigData", "hexbin_big", "hexbin_counts"]

#: Hexagons across the horizontal extent.
GRIDSIZE: Final = 40

register_messages(
    "viz",
    {
        "viz.option.hex_gridsize": {
            "en": "gridsize={gridsize!r}: give a whole number of hexagons from 5 to 500.",
            "fr": "gridsize={gridsize!r} : donnez un nombre entier d'hexagones de 5 à 500.",
        },
        "viz.option.hex_few": {
            "en": "only {n} row(s) have both {x!r} and {y!r}: at least 2 are needed.",
            "fr": "seule(s) {n} ligne(s) ont à la fois {x!r} et {y!r} : il en faut au moins 2.",
        },
    },
)


def hexbin_counts(
    x: FloatArray, y: FloatArray, gridsize: int
) -> tuple[FloatArray, FloatArray, IntArray, float, float]:
    """Count points in hexagonal cells, as ``Axes.hexbin`` does.

    Parameters
    ----------
    x, y
        The points (no ``NaN``, at least one).
    gridsize
        Hexagons across the horizontal extent.

    Returns
    -------
    tuple
        The centres of the non-empty cells (``x`` then ``y``), their counts, the width ``sx`` and
        the vertical step ``sy`` of the lattice (the hexagon is ``sx`` wide and ``2 sy / 3`` high).
    """
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    pad_x = 1e-9 * (xmax - xmin) or 1e-9
    pad_y = 1e-9 * (ymax - ymin) or 1e-9
    xmin, xmax, ymin, ymax = xmin - pad_x, xmax + pad_x, ymin - pad_y, ymax + pad_y
    nx = int(gridsize)
    ny = max(1, int(nx / math.sqrt(3)))
    sx, sy = (xmax - xmin) / nx, (ymax - ymin) / ny
    u, v = (x - xmin) / sx, (y - ymin) / sy
    ix1, iy1 = np.round(u).astype(np.int64), np.round(v).astype(np.int64)
    ix2, iy2 = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    d1 = (u - ix1) ** 2 + 3.0 * (v - iy1) ** 2
    d2 = (u - ix2 - 0.5) ** 2 + 3.0 * (v - iy2 - 0.5) ** 2
    first = d1 < d2
    ny1 = ny + 1
    counts1 = np.bincount(ix1[first] * ny1 + iy1[first], minlength=(nx + 1) * ny1)
    counts2 = np.bincount(ix2[~first] * ny + iy2[~first], minlength=nx * ny)
    a, b = np.nonzero(counts1.reshape(nx + 1, ny1))
    c, d = np.nonzero(counts2.reshape(nx, ny))
    centre_x = np.concatenate([xmin + a * sx, xmin + (c + 0.5) * sx])
    centre_y = np.concatenate([ymin + b * sy, ymin + (d + 0.5) * sy])
    count = np.concatenate(
        [counts1.reshape(nx + 1, ny1)[a, b], counts2.reshape(nx, ny)[c, d]]
    ).astype(np.int64)
    return centre_x, centre_y, count, sx, sy


@dataclass(frozen=True)
class HexbinBigData(Result):
    """What ``hexbin_big`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    centre_x, centre_y
        Centre of each non-empty hexagon.
    count
        Points in each hexagon.
    width, step
        Width of a hexagon and the vertical step of the lattice (a hexagon is ``2 / 3`` of a step
        high).
    n_obs
        Points counted.
    correlation
        Correlation of the points.
    """

    x_name: str
    y_name: str
    centre_x: FloatArray
    centre_y: FloatArray
    count: IntArray
    width: float
    step: float
    n_obs: int
    correlation: float

    def to_frame(self) -> pd.DataFrame:
        """Return the non-empty hexagons as a table.

        Returns
        -------
        pandas.DataFrame
            One row per hexagon: ``x`` and ``y`` of its centre, and ``count``.
        """
        import pandas as pd

        return pd.DataFrame({"x": self.centre_x, "y": self.centre_y, "count": self.count})


def hexbin_big(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    gridsize: int = GRIDSIZE,
    time: Any = None,
    lang: Lang | None = None,
) -> HexbinBigData:
    """Count the rows of the panel in hexagonal cells of the plane of ``x`` and ``y``.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    gridsize
        Hexagons across the horizontal extent, from 5 to 500 (default 40).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    HexbinBigData
        The counts of the non-empty hexagons.

    Raises
    ------
    VizError
        If ``gridsize`` is not a whole number from 5 to 500, or fewer than 2 rows have both
        variables.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if (
        isinstance(gridsize, bool)
        or not isinstance(gridsize, (int, np.integer))
        or not 5 <= gridsize <= 500
    ):
        key = "viz.option.hex_gridsize"
        raise VizError(message(key, lang, gridsize=gridsize), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    both = window.mask & ~np.isnan(xs) & ~np.isnan(ys)
    names = (found.names("x")[0], found.names("y")[0])
    if int(both.sum()) < 2:
        key = "viz.option.hex_few"
        raise VizError(message(key, lang, n=int(both.sum()), x=names[0], y=names[1]), key=key)
    px, py = xs[both], ys[both]
    centre_x, centre_y, count, sx, sy = hexbin_counts(px, py, int(gridsize))
    sd_x, sd_y = float(np.std(px)), float(np.std(py))
    correlation = (
        float(np.mean((px - px.mean()) * (py - py.mean())) / (sd_x * sd_y))
        if sd_x > 0 and sd_y > 0
        else float("nan")
    )
    return HexbinBigData(
        x_name=names[0],
        y_name=names[1],
        centre_x=centre_x,
        centre_y=centre_y,
        count=count,
        width=sx,
        step=sy,
        n_obs=int(px.size),
        correlation=correlation,
    )
