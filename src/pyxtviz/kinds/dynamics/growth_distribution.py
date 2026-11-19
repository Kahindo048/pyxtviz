"""``growth_distribution``: how the growth rates of the units are spread, period after period.

For each period, a box and whiskers over the growth rates of all the units that have one: the box
is the middle half (25th to 75th percentile), the line in it the median, the whiskers the 5th and
95th percentiles, and the dots the values beyond (the most extreme ones).  A box that rises is a
period of faster growth; a box that widens is a period where units grow at different speeds.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.growth_distribution import growth_distribution as compute
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values, time_step
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.gd_y": {"en": "Growth rate", "fr": "Taux de croissance"},
        "viz.label.gd_y_log": {"en": "Log growth", "fr": "Croissance en logarithme"},
        "viz.label.gd_note": {
            "en": "box: middle half, line: median, whiskers: 5th and 95th percentiles; "
            "{n} values beyond",
            "fr": "boîte : moitié centrale, trait : médiane, moustaches : 5e et 95e centiles ; "
            "{n} valeurs au-delà",
        },
        "viz.label.gd_title": {
            "en": "Growth of {name} over {periods} period(s)",
            "fr": "Croissance de {name} sur {periods} période(s)",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "How are the growth rates distributed, period after period?",
        "fr": "Comment se distribuent les taux de croissance, période après période ?",
    },
    summary="Box plot of the growth rates of the units in each period.",
    wave=2,
    gallery=(
        GalleryExample(
            "growth_distribution",
            "The yearly growth of output across countries, year after year.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("growth",),
)


@register_kind("growth_distribution", SPEC)
def growth_distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: int = 1,
    log: bool = False,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the distribution of the growth rates of the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column; when omitted, the first numeric variable that changes over time.
    periods
        Calendar periods the growth is measured over, from 1 to 20 (default 1).
    log
        Use the log difference instead of the relative change.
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the boxes.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the parts of a box.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the boxes are drawn on.

    Raises
    ------
    VizError
        If ``periods`` is not from 1 to 20 or no growth rate can be computed.
    """
    with open_canvas(
        "growth_distribution",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, periods=periods, log=log, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        x = time_axis_values(calendar, data.positions)
        width = 0.6 * time_step(calendar, data.positions)
        colour = canvas.colors[0]
        axes.vlines(x, data.p05, data.q1, color=theme_in_use.muted, linewidth=1.0, zorder=2)
        axes.vlines(x, data.q3, data.p95, color=theme_in_use.muted, linewidth=1.0, zorder=2)
        axes.bar(
            x,
            data.q3 - data.q1,
            bottom=data.q1,
            width=width,
            color=colour,
            alpha=0.55,
            edgecolor=colour,
            linewidth=0.9,
            zorder=3,
        )
        axes.hlines(
            data.median,
            x - width / 2,
            x + width / 2,
            color=theme_in_use.ink,
            linewidth=1.6,
            zorder=4,
        )
        if data.outlier_value.size:
            axes.scatter(
                time_axis_values(calendar, data.outlier_position),
                data.outlier_value,
                s=7,
                color=theme_in_use.muted,
                alpha=0.7,
                edgecolor="none",
                zorder=3,
            )
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, linestyle=":", zorder=1)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.gd_y_log" if data.log else "viz.label.gd_y", canvas.lang))
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.gd_note", canvas.lang, n=data.n_outliers),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.gd_title", canvas.lang, name=data.variable, periods=data.periods
        )
        return axes


__all__ = ["growth_distribution"]
