"""How to draw a cloud of points so that it stays readable and light from a handful to millions.

Three things change with the number of points: the marker shrinks (a big marker turns a dense cloud
into a blob), the points become more transparent (so that density shows), and above a threshold the
points are rasterised, so that a vector file (PDF, SVG) holds one picture of the cloud instead of
one marker per point.  Axes, labels and fitted lines stay vector.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.axes import Axes

#: Up to this number of points the markers are large and almost opaque.
SMALL_CLOUD = 400

#: From this number of points, the cloud is rasterised in vector files.
RASTERISE_FROM = 2_000

#: From this number of points, the cloud is drawn as one line of markers (see :func:`draw_cloud`).
STAMP_FROM = 200_000

#: The most transparent a point may become (below it, a lone point disappears).
MIN_ALPHA = 0.08


@dataclass(frozen=True)
class PointStyle:
    """Marker area (points squared), opacity, and whether to rasterise.

    Attributes
    ----------
    size
        Area of a marker, as matplotlib's ``s``.
    alpha
        Opacity from 0 to 1.
    rasterized
        True when the cloud is to be drawn as an image in vector files.
    """

    size: float
    alpha: float
    rasterized: bool


def point_style(n: int) -> PointStyle:
    """Return the style that suits a cloud of ``n`` points.

    Up to 400 points: size 14, opacity 0.8 (the style of the figures so far).  Beyond that the
    size is 4; the opacity stays 0.8 up to 1 600 points, then falls with the square root of the
    number of points (a cloud four times denser is half as opaque), down to ``MIN_ALPHA``; the
    cloud is rasterised from 2 000 points.
    """
    if n <= SMALL_CLOUD:
        return PointStyle(size=14.0, alpha=0.8, rasterized=False)
    alpha = max(MIN_ALPHA, min(0.8, 0.8 * (SMALL_CLOUD / n) ** 0.5 * 2))
    return PointStyle(size=4.0, alpha=alpha, rasterized=n >= RASTERISE_FROM)


def draw_cloud(
    ax: Axes,
    x: Any,
    y: Any,
    style: PointStyle,
    *,
    color: str,
    edge: str = "none",
    zorder: float = 3,
) -> Artist:
    """Draw a cloud of points on the axes, in the style given by :func:`point_style`.

    Up to ``STAMP_FROM - 1`` points the cloud is a ``PathCollection`` (``ax.scatter``).  From
    ``STAMP_FROM`` it is one ``Line2D`` of round markers without a line: Agg then stamps one cached
    picture of the marker per point instead of filling a path per point, which made a cloud of a
    million points take half a minute to draw (measured: 0.4 s against 10 s for 300 000 points).
    The markers have the same diameter and opacity; only the (invisible) edge is dropped.

    Parameters
    ----------
    ax
        The axes.
    x, y
        Coordinates of the points.
    style
        The size, opacity and rasterisation from :func:`point_style` for this number of points.
    color
        Colour of the points.
    edge
        Colour of the thin edge of a marker (collections only; ``"none"`` for none).
    zorder
        Drawing order.

    Returns
    -------
    matplotlib.artist.Artist
        The ``PathCollection`` or the ``Line2D`` that was added.
    """
    if len(x) < STAMP_FROM:
        return ax.scatter(
            x,
            y,
            s=style.size,
            color=color,
            alpha=style.alpha,
            edgecolor=edge,
            linewidth=0.3,
            zorder=zorder,
            rasterized=style.rasterized,
        )
    (line,) = ax.plot(
        x,
        y,
        linestyle="",
        marker="o",
        markersize=style.size**0.5,  # the area of a marker is the square of its diameter here
        markeredgewidth=0,
        color=color,
        alpha=style.alpha,
        zorder=zorder,
        rasterized=style.rasterized,
    )
    return line


__all__ = [
    "MIN_ALPHA",
    "RASTERISE_FROM",
    "SMALL_CLOUD",
    "STAMP_FROM",
    "PointStyle",
    "draw_cloud",
    "point_style",
]
