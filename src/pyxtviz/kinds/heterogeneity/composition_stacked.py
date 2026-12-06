"""``composition_stacked``: how the total of a variable is split among groups, over time.

Stacked areas: in each period, the sum of the variable over the units of each group of a column
(regions, sectors).  The height of the stack is the total of the period; with ``share=True`` every
period is divided by its total and the figure shows the composition alone.  Groups are named in
their area.  More than eight groups are not told apart: the heaviest are kept and the others are
gathered in a grey area.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.composition_stacked import composition_stacked as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cs_total": {"en": "Total of {name}", "fr": "Total de {name}"},
        "viz.label.cs_share": {
            "en": "Share of the total of {name}",
            "fr": "Part du total de {name}",
        },
        "viz.label.cs_title": {
            "en": "{name} by {by}",
            "fr": "{name} selon {by}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "How does the composition by group change over time (stacked areas)?",
        "fr": "Comment la composition par groupe évolue-t-elle (aires empilées) ?",
    },
    summary="Stacked areas: the sum of the variable in each group of a column, period by period.",
    wave=2,
    gallery=(
        GalleryExample(
            "composition_stacked",
            "The output of the countries of each region, stacked, as a share of the total.",
            ("output",),
            {"by": "region", "share": True},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("composition_stacked", SPEC)
def composition_stacked(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    share: bool = False,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the sum of a variable in each group of a column as stacked areas.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    by
        Required: the column that defines the groups.
    share
        Divide each period by its total, so that the areas fill the height 0 to 1.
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
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the groups.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the areas are drawn on.

    Raises
    ------
    VizError
        If ``by`` is not given, the variable has negative values, or its total is zero.
    """
    with open_canvas(
        "composition_stacked",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, by=by, share=share, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        x = time_axis_values(calendar, data.positions)
        m = len(data.labels)
        colours = group_colors(
            m, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        names = group_names(data.labels, data.pooled, canvas.lang)
        parts = np.nan_to_num(data.parts)
        polygons = axes.stackplot(x, parts, colors=list(colours), alpha=0.9, zorder=3)
        for i, polygon in enumerate(polygons):
            hatch = canvas.hatch(i)
            if hatch:
                polygon.set_hatch(hatch)
        if data.share:
            axes.set_ylim(0, 1)
        else:
            axes.set_ylim(bottom=0)
        axes.set_xlim(float(x[0]), float(x[-1]))
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(
            label(
                "viz.label.cs_share" if data.share else "viz.label.cs_total",
                canvas.lang,
                name=data.variable,
            )
        )
        format_time_axis(axes, calendar)
        axes.legend(
            handles=[
                Patch(facecolor=c, hatch=canvas.hatch(i) or None, label=n)
                for i, (c, n) in enumerate(zip(colours, names, strict=True))
            ][::-1],
            frameon=False,
            loc="upper left",
            bbox_to_anchor=(1.0, 1.0),
        )
        canvas.default_title = label(
            "viz.label.cs_title", canvas.lang, name=data.variable, by=data.by
        )
        return axes


__all__ = ["composition_stacked"]
