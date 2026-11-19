"""``cohort_means``: do the cohorts of adoption follow different trajectories.

A cohort is the set of units whose event (the treatment, the reform) happens in the same period.
One line per cohort: the mean of the variable over its units, period after period, with a triangle
at the period of the event; the units never treated are the grey line.  Lines that move together
before their event and part after it point to an effect; lines that part before it point to a
difference that has nothing to do with the event.  The cohorts are told apart up to seven (the most
populous); the others are gathered in one dashed line.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.cohort_means import cohort_means as compute
from pyxtviz.draw.labels import end_labels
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
        "viz.label.cm_cohort": {"en": "{period} ({n})", "fr": "{period} ({n})"},
        "viz.label.cm_other": {"en": "other cohorts ({n})", "fr": "autres cohortes ({n})"},
        "viz.label.cm_never": {"en": "never treated ({n})", "fr": "jamais traitées ({n})"},
        "viz.label.cm_note": {
            "en": "triangle: period of the event; in brackets: units of the cohort",
            "fr": "triangle : période de l'événement ; entre parenthèses : unités de la cohorte",
        },
        "viz.label.cm_title": {
            "en": "{name} by cohort of {event}",
            "fr": "{name} par cohorte de {event}",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "Do the cohorts of adoption follow different trajectories?",
        "fr": "Les cohortes d'adoption suivent-elles des trajectoires différentes ?",
    },
    summary="The mean of the variable in each cohort of adoption and in the units never treated.",
    wave=2,
    gallery=(
        GalleryExample(
            "cohort_means",
            "The mean growth of the countries that adopted the reform in the same year.",
            ("growth",),
            {"indicator": "reform"},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("event_time",),
)


@register_kind("cohort_means", SPEC)
def cohort_means(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the mean of a variable in each cohort of adoption.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (constant within the unit, missing if
        never treated).  Exactly one of ``indicator`` and ``event_period`` is given.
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
        Name of a palette, a list of colours or a ``Palette``; one colour per cohort.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the cohorts are named at the end of their line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If the event is not defined (give exactly one of ``indicator`` and ``event_period``) or no
        unit has one.
    """
    import matplotlib

    with open_canvas(
        "cohort_means",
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
            panel,
            variable,
            indicator=indicator,
            event_period=event_period,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.1
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        m = data.mean.shape[0]
        lines, names, colours = [], [], []
        for i in range(m):
            event = int(data.cohort_event[i])
            other = event < 0
            colour = theme_in_use.muted if other else canvas.colors[i % len(canvas.colors)]
            axes.plot(
                x,
                data.mean[i],
                color=colour,
                linewidth=1.3 * base,
                linestyle="--" if other else "-",
                zorder=3,
            )
            if not other and event in data.positions:
                at = int(np.searchsorted(data.positions, event))
                if np.isfinite(data.mean[i][at]):
                    axes.scatter(
                        [x[at]],
                        [data.mean[i][at]],
                        marker="^",
                        s=44,
                        color=colour,
                        edgecolor=theme_in_use.background,
                        linewidth=0.6,
                        zorder=5,
                    )
            lines.append(data.mean[i])
            names.append(
                label("viz.label.cm_other", canvas.lang, n=int(data.size[i]))
                if other
                else label(
                    "viz.label.cm_cohort",
                    canvas.lang,
                    period=calendar.labels([event])[0],
                    n=int(data.size[i]),
                )
            )
            colours.append(colour)
        if data.has_controls:
            axes.plot(x, data.control_mean, color=theme_in_use.grey, linewidth=1.6 * base, zorder=2)
            lines.append(data.control_mean)
            names.append(label("viz.label.cm_never", canvas.lang, n=data.n_never))
            colours.append(theme_in_use.muted)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(data.variable)
        format_time_axis(axes, calendar)
        end_labels(axes, x, lines, names, colours)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.cm_note", canvas.lang),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.cm_title", canvas.lang, name=data.variable, event=data.event
        )
        return axes


__all__ = ["cohort_means"]
