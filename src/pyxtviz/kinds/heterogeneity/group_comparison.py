"""``group_comparison``: how groups of units compare, over time and in distribution.

Two panels that share the scale of the variable.  On the left, the median of each group in each
period with its quartile band, each group in its own colour and named at the end of its line; on the
right, the distribution of all the group's values as a box plot (box: quartiles; bar: median;
whiskers: 1.5 interquartile ranges; dots: values beyond).  Groups come from a column (``by``): the
regions of the countries, the treated and the control.  More than eight groups are not told apart:
the eight most frequent are kept and the rest are gathered in one grey group.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.group_comparison import group_comparison as compute
from pyxtviz.draw.bands import draw_line_with_band
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.labels import end_label
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.gc_title": {"en": "{name} by {by}", "fr": "{name} selon {by}"},
        "viz.label.gc_other": {
            "en": "other groups ({n})",
            "fr": "autres groupes ({n})",
        },
        "viz.label.gc_over_time": {
            "en": "Median and quartiles by period",
            "fr": "Médiane et quartiles par période",
        },
        "viz.label.gc_distribution": {
            "en": "Distribution of all values",
            "fr": "Distribution de toutes les valeurs",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="figure",
    question={
        "en": "How do groups (regions, treatment) compare, in distribution and in trajectory?",
        "fr": "Comment des groupes (régions, traitement) se comparent-ils, en distribution et en "
        "trajectoire ?",
    },
    summary="The median path and the distribution of the variable in each group of a column.",
    wave=1,
    gallery=(
        GalleryExample(
            "group_comparison",
            "Growth by region: the median and quartiles by year, and the distribution of all "
            "the values.",
            ("growth",),
            {"by": "region"},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("group_mean",),
)


@register_kind("group_comparison", SPEC)
def group_comparison(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the median path and the distribution of a variable in each group of ``by``.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    by
        Required: the column (or index level) that defines the groups, of any type.  A column that
        changes within a unit (a treatment) groups the observations.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the groups are named on the figure.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``by`` is not given, or another option is invalid.
    """
    import matplotlib

    with open_canvas(
        "group_comparison",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, by=by, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, theme_in_use.panel_height)
        left, right = fig.subplots(
            1, 2, sharey=True, gridspec_kw={"width_ratios": [2.4, 1.0], "wspace": 0.05}
        )
        base = matplotlib.rcParams["lines.linewidth"]
        m = data.n_groups
        colours = group_colors(
            m, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        names = [
            label("viz.label.gc_other", canvas.lang, n=data.pooled) if name is None else str(name)
            for name in data.labels
        ]
        for g in range(m):
            x = time_axis_values(calendar, data.positions[g])
            draw_line_with_band(
                left,
                x,
                data.median[g],
                data.q1[g],
                data.q3[g],
                color=colours[g],
                linewidth=1.0 * base,
                alpha=0.13,
                zorder=3,
            )
            end_label(left, x, data.median[g], names[g], color=colours[g])
        left.set_xlabel(panel.time_name)
        left.set_ylabel(data.variable)
        left.set_title(
            label("viz.label.gc_over_time", canvas.lang),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        format_time_axis(left, calendar)

        rows = np.arange(m)
        reach = np.isfinite(data.whisker_low)
        right.vlines(
            rows[reach], data.whisker_low[reach], data.box_q1[reach], color=theme_in_use.muted
        )
        right.vlines(
            rows[reach], data.box_q3[reach], data.whisker_high[reach], color=theme_in_use.muted
        )
        right.bar(
            rows,
            data.box_q3 - data.box_q1,
            bottom=data.box_q1,
            width=0.6,
            color=colours,
            alpha=0.6,
            edgecolor=colours,
            linewidth=0.9,
            zorder=3,
        )
        right.hlines(
            data.box_median,
            rows - 0.3,
            rows + 0.3,
            color=theme_in_use.ink,
            linewidth=1.6,
            zorder=4,
        )
        if data.outlier_group.size:
            right.scatter(
                data.outlier_group, data.outlier_value, s=8, color=theme_in_use.muted, zorder=3
            )
        right.set_xticks(rows, names, fontsize="x-small", rotation=30 if m > 4 else 0)
        right.set_xlim(-0.6, m - 0.4)
        right.grid(axis="x", visible=False)
        right.tick_params(labelleft=False)
        wrap_to_axes(  # the narrow panel: in a large font the title would run past the picture
            right.set_title(
                label("viz.label.gc_distribution", canvas.lang),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            right,
        )
        canvas.default_title = label(
            "viz.label.gc_title", canvas.lang, name=data.variable, by=data.by
        )
        return fig


__all__ = ["group_comparison"]
