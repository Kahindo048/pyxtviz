"""``time_effects``: the average effect of each period, net of the units, with its uncertainty.

The dot is the mean, over the units observed in the period, of the deviation of the variable from
the mean of its own unit; the bar is its interval.  What the units have for good is removed, so
what remains is what happens to every unit in that period (a shock, a trend, a cycle).  A bar that
excludes zero is a period that differs from the unit's own average beyond what the spread among
units explains.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.time_effects import time_effects as compute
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
        "viz.label.te_y": {
            "en": "Deviation from the unit mean",
            "fr": "Écart à la moyenne de l'unité",
        },
        "viz.label.te_note": {
            "en": "{n} units; bars: {level:.0f} % intervals of the mean",
            "fr": "{n} unités ; barres : intervalles à {level:.0f} % de la moyenne",
        },
        "viz.label.te_title": {
            "en": "{name}: effect of each period",
            "fr": "{name} : effet de chaque période",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "What is the average effect of each period, with its uncertainty?",
        "fr": "Quel est l'effet moyen de chaque période, avec son incertitude ?",
    },
    summary="The mean deviation from the unit mean in each period, with an interval.",
    wave=2,
    gallery=(
        GalleryExample(
            "time_effects",
            "The average deviation of growth from the mean of its country, year by year.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("group_mean",),
)


@register_kind("time_effects", SPEC)
def time_effects(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    level: float = 0.95,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the average deviation from the unit mean in each period, with its interval.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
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
        Accepted for uniformity; the note names the bars.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the effects are drawn on.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or no unit is observed twice.
    """
    import matplotlib

    with open_canvas(
        "time_effects",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, level=level, time=time, lang=canvas.lang)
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
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
        known = np.isfinite(data.low)
        axes.vlines(
            x[known],
            data.low[known],
            data.high[known],
            color=colour,
            linewidth=1.3 * base,
            zorder=3,
        )
        axes.plot(x, data.effect, color=colour, linewidth=0.8 * base, alpha=0.5, zorder=3)
        axes.scatter(
            x,
            data.effect,
            s=26,
            color=colour,
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=4,
        )
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.te_y", canvas.lang))
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.te_note", canvas.lang, n=data.n_units, level=100 * data.level),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.te_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["time_effects"]
