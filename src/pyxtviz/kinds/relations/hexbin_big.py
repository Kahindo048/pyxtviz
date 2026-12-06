"""``hexbin_big``: how to see a cloud of millions of points.

The plane of ``x`` and ``y`` is cut in hexagons and each one is coloured by the number of points it
holds, with a colour bar that reads in points.  The picture weighs the same for a thousand points
as for a hundred million, shows where the mass is (a scatter plot of a million points is a black
blob), and keeps the shape of the cloud.  When the counts range over more than two orders of
magnitude the colour scale is logarithmic, so that the sparse edges are not lost.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.colors import LogNorm, Normalize
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.hexbin_big import GRIDSIZE
from pyxtviz.data.relations.hexbin_big import hexbin_big as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: Ratio of the largest to the smallest count from which the colour scale is logarithmic.
_LOG_FROM = 100

register_messages(
    "viz",
    {
        "viz.label.hex_bar": {"en": "Points per hexagon", "fr": "Points par hexagone"},
        "viz.label.hex_bar_log": {
            "en": "Points per hexagon (log scale)",
            "fr": "Points par hexagone (échelle log)",
        },
        "viz.label.hex_note": {
            "en": "{n} points in {cells} hexagons; correlation {r:.2f}",
            "fr": "{n} points dans {cells} hexagones ; corrélation {r:.2f}",
        },
        "viz.label.hex_title": {"en": "{y} against {x}", "fr": "{y} selon {x}"},
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "How can a cloud of millions of points be seen (hexagonal bins)?",
        "fr": "Comment voir un nuage de millions de points ?",
    },
    summary="The plane of x and y cut in hexagons, coloured by the number of points in each.",
    wave=2,
    gallery=(
        GalleryExample(
            "hexbin_big",
            "Growth against income, every observation counted in hexagons.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("hexbin_big", SPEC)
def hexbin_big(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    gridsize: int = GRIDSIZE,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the points of ``y`` against ``x`` counted in hexagons.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    gridsize
        Hexagons across the horizontal extent, from 5 to 500 (default 40).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette (a continuous one: ``"viridis"``, ``"cividis"``), the colours of the
        counts.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the hexagons are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, or ``gridsize`` is not from 5 to 500.
    """
    with open_canvas(
        "hexbin_big",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(
            panel, cast("str", x), cast("str", y), gridsize=gridsize, time=time, lang=canvas.lang
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        w, h = data.width, data.step
        top, bottom = int(np.max(data.count)), int(np.min(data.count))
        corners = np.array(
            [[0.5, -0.5], [0.5, 0.5], [0.0, 1.0], [-0.5, 0.5], [-0.5, -0.5], [0.0, -1.0]]
        )
        corners = corners * [w, h / 3]  # the hexagon of Axes.hexbin: w wide, 2 h / 3 high
        cells = [
            np.c_[cx + corners[:, 0], cy + corners[:, 1]]
            for cx, cy in zip(data.centre_x, data.centre_y, strict=True)
        ]
        use_log = top >= _LOG_FROM * bottom
        norm = (
            LogNorm(vmin=float(bottom), vmax=float(top))
            if use_log
            else Normalize(vmin=0.0, vmax=float(top))
        )
        collection = PolyCollection(
            cells,
            array=data.count.astype(float),
            cmap=canvas.cmap,
            norm=norm,
            edgecolors="face",
            linewidths=0.2,
            zorder=3,
        )
        axes.add_collection(collection)
        axes.set_xlim(float(np.min(data.centre_x)) - w, float(np.max(data.centre_x)) + w)
        axes.set_ylim(float(np.min(data.centre_y)) - h, float(np.max(data.centre_y)) + h)
        axes.set_xlabel(data.x_name)
        axes.set_ylabel(data.y_name)
        bar = axes.figure.colorbar(collection, ax=axes, shrink=0.85, pad=0.02, fraction=0.04)
        bar.set_label(
            label("viz.label.hex_bar_log" if use_log else "viz.label.hex_bar", canvas.lang)
        )
        bar.outline.set_visible(False)
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.hex_note",
                canvas.lang,
                n=data.n_obs,
                cells=data.count.size,
                r=data.correlation,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.hex_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        return axes


__all__ = ["hexbin_big"]
