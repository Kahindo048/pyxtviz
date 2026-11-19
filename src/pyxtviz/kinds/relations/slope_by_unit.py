"""``slope_by_unit``: how the slopes of ``y`` on ``x`` are spread from one unit to the next.

A histogram of the least-squares slopes of the units (each fitted on its own rows).  The solid line
is the median of the slopes, the dashed one the slope of the deviations from the unit means (the
within slope) and the dotted one the slope of all the rows together (the pooled slope).  It is a
description of the units, not a test: a unit with few rows has a very uncertain slope, so part of
the spread is noise.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.slope_by_unit import slope_by_unit as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.sbu_x": {
            "en": "Slope of {y} on {x}, by unit",
            "fr": "Pente de {y} sur {x}, par unité",
        },
        "viz.label.sbu_y": {"en": "Units", "fr": "Unités"},
        "viz.label.sbu_lines": {
            "en": "solid: median {median:.3g}; dashed: within {within:.3g}; dotted: pooled "
            "{pooled:.3g}",
            "fr": "trait plein : médiane {median:.3g} ; tirets : intra-unité {within:.3g} ; "
            "pointillés : poolée {pooled:.3g}",
        },
        "viz.label.sbu_note": {
            "en": "{n} of {total} units have a slope; {positive:.0f} % are positive{beyond}",
            "fr": "{n} unités sur {total} ont une pente ; {positive:.0f} % sont positives{beyond}",
        },
        "viz.label.sbu_beyond": {
            "en": "; {n} beyond the axis",
            "fr": " ; {n} au-delà de l'axe",
        },
        "viz.label.slu_title": {
            "en": "{y} on {x}: slope of each unit",
            "fr": "{y} selon {x} : pente de chaque unité",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "How are the slopes of y on x of the units distributed?",
        "fr": "Comment les pentes unitaires de y sur x se distribuent-elles ?",
    },
    summary="Histogram of the slope of each unit, with the median, within and pooled slopes.",
    wave=2,
    gallery=(
        GalleryExample(
            "slope_by_unit",
            "The slope of growth on income in each country, with the within and pooled slopes.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("slope_by_unit", SPEC)
def slope_by_unit(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the histogram of the slope of ``y`` on ``x`` of each unit.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes of each unit's fit (required).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the three lines.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the histogram is drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, or fewer than 5 units have a slope.
    """
    import matplotlib

    with open_canvas(
        "slope_by_unit",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, cast("str", x), cast("str", y), time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        axes.bar(
            data.edges[:-1],
            data.counts,
            width=np.diff(data.edges),
            align="edge",
            color=canvas.colors[0],
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=3,
        )
        marks = (
            (data.median, "-", theme_in_use.ink),
            (data.within, "--", canvas.colors[1 % len(canvas.colors)]),
            (data.pooled, ":", theme_in_use.muted),
        )
        for value, style, colour in marks:
            if np.isfinite(value):
                axes.axvline(value, color=colour, linestyle=style, linewidth=1.2 * base, zorder=4)
        axes.set_xlabel(label("viz.label.sbu_x", canvas.lang, y=data.y_name, x=data.x_name))
        axes.set_ylabel(label("viz.label.sbu_y", canvas.lang))
        beyond = data.n_below + data.n_above
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.sbu_lines",
                canvas.lang,
                median=data.median,
                within=data.within,
                pooled=data.pooled,
            )
            + "\n"
            + label(
                "viz.label.sbu_note",
                canvas.lang,
                n=data.n_units,
                total=data.n_total,
                positive=100 * data.share_positive,
                beyond=label("viz.label.sbu_beyond", canvas.lang, n=beyond) if beyond else "",
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.slu_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        return axes


__all__ = ["slope_by_unit"]
