"""``corr_over_time``: does the correlation of two variables change from one period to the next.

For every period, the correlation of ``x`` and ``y`` across the units observed in it, as a dot with
its interval (Fisher's transformation); the dotted line is the correlation of all the rows
together, which mixes the periods.  A correlation that drifts is a relation that changes; one that
stays within the intervals of its neighbours is steady.  A period with fewer than five units has no
dot.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.corr_over_time import corr_over_time as compute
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
        "viz.label.cot_y": {"en": "Correlation", "fr": "Corrélation"},
        "viz.label.cot_note": {
            "en": "dotted: all rows together {r:.2f}; bars: {level:.0f} % intervals",
            "fr": "pointillés : toutes les lignes ensemble {r:.2f} ; barres : intervalles à "
            "{level:.0f} %",
        },
        "viz.label.cot_title": {
            "en": "Correlation of {x} and {y} in each period",
            "fr": "Corrélation de {x} et {y} dans chaque période",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "Does the correlation of two variables change from one period to the next?",
        "fr": "La corrélation entre deux variables change-t-elle d'une période à l'autre ?",
    },
    summary="The correlation of x and y across the units in each period, with its interval.",
    wave=2,
    gallery=(
        GalleryExample(
            "corr_over_time",
            "The correlation of income and growth across the countries, year by year.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("corr_over_time", SPEC)
def corr_over_time(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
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
    """Draw the correlation of ``x`` and ``y`` across the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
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
        Accepted for uniformity; the note names the line and the bars.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the correlations are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``level`` is not strictly between 0 and 1, or no period
        can give a correlation.
    """
    import matplotlib

    with open_canvas(
        "corr_over_time",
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
            panel, cast("str", x), cast("str", y), level=level, time=time, lang=canvas.lang
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        t = time_axis_values(calendar, data.positions)
        colour = canvas.colors[0]
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
        if np.isfinite(data.overall):
            axes.axhline(
                data.overall, color=theme_in_use.muted, linewidth=base, linestyle=":", zorder=2
            )
        known = np.isfinite(data.low)
        axes.vlines(
            t[known],
            data.low[known],
            data.high[known],
            color=colour,
            linewidth=1.3 * base,
            zorder=3,
        )
        shown = np.isfinite(data.r)
        axes.plot(t[shown], data.r[shown], color=colour, linewidth=0.8 * base, alpha=0.5, zorder=3)
        axes.scatter(
            t[shown],
            data.r[shown],
            s=26,
            color=colour,
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=4,
        )
        axes.set_ylim(-1.05, 1.05)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.cot_y", canvas.lang))
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.cot_note", canvas.lang, r=data.overall, level=100 * data.level),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.cot_title", canvas.lang, x=data.x_name, y=data.y_name
        )
        return axes


__all__ = ["corr_over_time"]
