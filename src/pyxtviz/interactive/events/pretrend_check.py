"""``pretrend_check``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.pretrend_check`: the computation is the same
(``pyxtviz.data.pretrend_check``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.pretrend_check import DEFAULT_WINDOW
from pyxtviz.data.events.pretrend_check import pretrend_check as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("pretrend_check")
def pretrend_check(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw treated units and controls around the event, and the gap between them.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    window
        ``(start, end)`` in periods from the event, ``start < 0 <= end`` (default ``(-5, 3)``);
        an end ``None`` goes as far as the data.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the treated
        units, the second the gap.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lines are named at their end.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``window`` is invalid or has no period before the event, the event is not defined, or
        no cohort has both treated units and controls.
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
            window=window,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        x = data.steps.astype(float)
        treated_colour, gap_colour = scene.colors[0], scene.colors[1 % len(scene.colors)]
        fig.add_shape(
            type="rect",
            xref="x",
            yref="y domain",
            x0=-0.5,
            x1=float(x[-1]) + 0.5,
            y0=0,
            y1=1,
            fillcolor=theme.grid,
            opacity=0.5,
            line={"width": 0},
            layer="below",
        )
        scene.hline(0.0, theme.muted, dash="solid", width=0.6)
        scene.vline(-0.5, theme.muted, dash="dot")
        names = [
            label("viz.label.pt_treated", scene.lang, n=data.n_treated),
            label("viz.label.pt_control", scene.lang, n=data.n_control),
            label("viz.label.pt_gap", scene.lang),
        ]
        lines: list[tuple[Any, Any, str, str, float, str]] = [
            (data.control_mean, data.control_count, theme.grey, "solid", 2.4, names[1]),
            (data.treated_mean, data.treated_count, treated_colour, "solid", 2.4, names[0]),
            (data.gap, None, gap_colour, "dash", 1.8, names[2]),
        ]
        for values, count, colour, dash, weight, name in lines:
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                line={"color": colour, "width": weight, "dash": dash},
                name=name,
                customdata=count,
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>step %{x:.0f}<br>%{y:.4g}"
                    + ("<br>%{customdata} units" if count is not None else "")
                    + "<extra></extra>"
                ),
                showlegend=False,
            )
        fig.update_xaxes(title_text=label("viz.label.pt_xlabel", scene.lang, event=data.event))
        fig.update_yaxes(title_text=label("viz.label.pt_ylabel", scene.lang, name=data.variable))
        scene.end_labels(
            x,
            [data.treated_mean, data.control_mean, data.gap],
            names,
            [treated_colour, theme.muted, gap_colour],
        )
        key = "viz.label.pt_note" if np.isfinite(data.slope) else "viz.label.pt_note_noslope"
        fig.add_annotation(
            text=label(key, scene.lang, slope=data.slope, cohorts=data.n_cohorts),
            xref="paper",
            yref="paper",
            x=0,
            y=-0.2,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.default_title = label("viz.label.pt_title", scene.lang, name=data.variable)
        return fig


__all__ = ["pretrend_check"]
