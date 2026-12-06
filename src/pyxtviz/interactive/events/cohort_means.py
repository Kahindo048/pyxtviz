"""``cohort_means``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.cohort_means`: the computation is the same
(``pyxtviz.data.cohort_means``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.cohort_means import cohort_means as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("cohort_means")
def cohort_means(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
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
    width, height
        Size in pixels (default: the size of the theme).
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
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the event is not defined (give exactly one of ``indicator`` and ``event_period``) or no
        unit has one.
    """
    with open_scene(
        width=width,
        height=height,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as scene:
        data = compute(
            panel,
            variable,
            indicator=indicator,
            event_period=event_period,
            time=time,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        m = data.mean.shape[0]
        lines, names, colours = [], [], []
        for i in range(m):
            event = int(data.cohort_event[i])
            other = event < 0
            colour = theme.muted if other else scene.colors[i % len(scene.colors)]
            name = (
                label("viz.label.cm_other", scene.lang, n=int(data.size[i]))
                if other
                else label(
                    "viz.label.cm_cohort",
                    scene.lang,
                    period=calendar.labels([event])[0],
                    n=int(data.size[i]),
                )
            )
            fig.add_scatter(
                x=x,
                y=data.mean[i],
                mode="lines",
                line={"color": colour, "width": 2, "dash": "dash" if other else "solid"},
                name=name,
                customdata=data.count[i],
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}"
                    "<br>%{customdata} units<extra></extra>"
                ),
                showlegend=False,
            )
            if not other and event in data.positions:
                at = int(np.searchsorted(data.positions, event))
                if np.isfinite(data.mean[i][at]):
                    fig.add_scatter(
                        x=[x[at]],
                        y=[data.mean[i][at]],
                        mode="markers",
                        marker={
                            "symbol": "triangle-up",
                            "size": 11,
                            "color": colour,
                            "line": {"color": theme.background, "width": 1},
                        },
                        hovertemplate="event of the cohort<br>%{x}<extra></extra>",
                        showlegend=False,
                    )
            lines.append(data.mean[i])
            names.append(name)
            colours.append(colour)
        if data.has_controls:
            name = label("viz.label.cm_never", scene.lang, n=data.n_never)
            fig.add_scatter(
                x=x,
                y=data.control_mean,
                mode="lines",
                line={"color": theme.grey, "width": 2.6},
                name=name,
                customdata=data.control_count,
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}"
                    "<br>%{customdata} units<extra></extra>"
                ),
                showlegend=False,
            )
            lines.append(data.control_mean)
            names.append(name)
            colours.append(theme.muted)
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=data.variable)
        scene.end_labels(x, lines, names, colours)
        scene.note(label("viz.label.cm_note", scene.lang))
        scene.default_title = label(
            "viz.label.cm_title", scene.lang, name=data.variable, event=data.event
        )
        return fig


__all__ = ["cohort_means"]
