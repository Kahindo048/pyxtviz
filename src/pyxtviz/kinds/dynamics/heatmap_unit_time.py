"""``heatmap_unit_time``: what shape has the variable over the whole grid of units and periods.

A map with one row per unit and one column per period, coloured by the value of the variable, the
units in order of their mean (the highest at the top) unless ``sort="unit"``.  Horizontal bands are
units that sit high or low for good, vertical bands are periods that move all the units together,
and grey cells are not observed.  A map of more than a thousand units is summarised in blocks of
neighbouring rows, and the figure says so.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.heatmap_unit_time import heatmap_unit_time as compute
from pyxtviz.draw.heat import draw_heat
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.hut_units_mean": {
            "en": "Units, the highest mean first",
            "fr": "Unités, la moyenne la plus haute d'abord",
        },
        "viz.label.hut_units": {"en": "Units", "fr": "Unités"},
        "viz.label.hut_blocks": {
            "en": "each row is the mean of {n} neighbouring units",
            "fr": "chaque ligne est la moyenne de {n} unités voisines",
        },
        "viz.label.hut_title": {
            "en": "{name}: every unit, every period",
            "fr": "{name} : chaque unité, chaque période",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "What is the general shape of the variable over the whole grid of units and periods?",
        "fr": "Quelle forme générale a la variable sur toute la grille unités × périodes ?",
    },
    summary="A map of the variable for every unit (rows) and every period (columns).",
    wave=1,
    gallery=(
        GalleryExample(
            "heatmap_unit_time",
            "Growth for every country and year, the countries with the highest mean at the top; "
            "grey cells are not observed.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)

#: With this many units or fewer, each row is named at the side of the map.
_NAMED_UP_TO = 40


@register_kind("heatmap_unit_time", SPEC)
def heatmap_unit_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    sort: Literal["mean", "unit"] = "mean",
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw a map of a variable over the units and the periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"mean"`` (default: the unit with the highest mean first) or ``"unit"`` (the order of the
        panel).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A sequential palette for the scale (default ``viridis``); a categorical one is ignored.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``sort`` is not ``"mean"`` or ``"unit"``.
    """
    with open_canvas(
        "heatmap_unit_time",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, sort=sort, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        image, reduced = draw_heat(axes, data.grid, cmap=canvas.cmap, bad=theme_in_use.grid)
        n = data.positions.size
        ticks = np.arange(0, n, max(1, -(-n // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.grid(False)
        axes.set_xlabel(panel.time_name)
        if data.n_units <= _NAMED_UP_TO:
            axes.set_yticks(
                range(data.n_units), [str(unit) for unit in data.labels], fontsize="x-small"
            )
        else:
            axes.set_yticks([])
        ordered = "viz.label.hut_units_mean" if sort == "mean" else "viz.label.hut_units"
        axes.set_ylabel(label(ordered, canvas.lang))
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.85, pad=0.02, fraction=0.04)
        bar.set_label(data.variable)
        bar.outline.set_visible(False)
        if reduced.row_block > 1:
            axes.text(
                0.99,
                -0.16,
                label("viz.label.hut_blocks", canvas.lang, n=reduced.row_block),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        canvas.default_title = label("viz.label.hut_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["heatmap_unit_time"]
