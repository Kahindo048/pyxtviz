"""``period_summary``: the centre and the spread of a variable, period after period.

The median of the units in each period as a solid line, the mean as a dashed one, the middle half
(25th to 75th percentile) as a dark band and the middle nine tenths (5th to 95th) as a light one,
all over every unit of the panel.  When the mean leaves the median, a few extreme units are pulling
it; when the bands widen, the units are drifting apart.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.period_summary import period_summary as compute
from pyxtviz.draw.bands import draw_band
from pyxtviz.draw.labels import end_label
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ps_median": {"en": "median", "fr": "médiane"},
        "viz.label.ps_mean": {"en": "mean", "fr": "moyenne"},
        "viz.label.ps_note": {
            "en": "bands: 25th to 75th and 5th to 95th percentile of all units",
            "fr": "bandes : 25e à 75e et 5e à 95e centile de toutes les unités",
        },
        "viz.label.ps_title": {
            "en": "{name}: centre and spread by period",
            "fr": "{name} : centre et dispersion par période",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "What are the centre and the spread of the variable in each period?",
        "fr": "Quelle est la tendance centrale et la dispersion (moyenne, médiane, quantiles) par "
        "période ?",
    },
    summary="The median, the mean and two percentile bands of the variable in each period.",
    wave=1,
    gallery=(
        GalleryExample(
            "period_summary",
            "The median, the mean and the 25-75 and 5-95 percentile bands of growth by year.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("group_mean",),
)


@register_kind("period_summary", SPEC)
def period_summary(
    panel: ExtendedPanelLike,
    variable: str | None = None,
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
    """Draw the median, the mean and two percentile bands of a variable by period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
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
        Accepted for uniformity; the lines are named on the figure and the note names the bands.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the summary is drawn on.
    """
    import matplotlib

    with open_canvas(
        "period_summary",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        colour = canvas.colors[0]
        draw_band(axes, x, data.p05, data.p95, color=colour, alpha=0.12, zorder=1.5)
        draw_band(axes, x, data.q1, data.q3, color=colour, alpha=0.26, zorder=1.8)
        axes.plot(x, data.median, color=colour, linewidth=1.15 * base, zorder=3)
        axes.plot(
            x, data.mean, color=theme_in_use.ink, linewidth=0.9 * base, linestyle="--", zorder=4
        )
        last = int(np.flatnonzero(np.isfinite(data.median))[-1])  # a period with a value
        above = 7 if data.mean[last] >= data.median[last] else -7  # the mean's name goes away from
        end_label(  # the median's, so that the two do not write over each other
            axes,
            x,
            data.median,
            label("viz.label.ps_median", canvas.lang),
            color=colour,
            xytext=(3, -above),
        )
        end_label(
            axes,
            x,
            data.mean,
            label("viz.label.ps_mean", canvas.lang),
            color=theme_in_use.ink,
            xytext=(3, above),
        )
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(data.variable)
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.ps_note", canvas.lang),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.ps_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["period_summary"]
