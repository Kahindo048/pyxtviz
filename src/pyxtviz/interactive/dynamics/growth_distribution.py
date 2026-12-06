"""``growth_distribution``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.growth_distribution`: the computation is the same
(``pyxtviz.data.growth_distribution``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.growth_distribution import growth_distribution as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    open_scene,
    with_opacity,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("growth_distribution")
def growth_distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: int = 1,
    log: bool = False,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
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
    width, height
        Size in pixels (default: the size of the theme).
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
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``periods`` is not from 1 to 20 or no growth rate can be computed.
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
        data = compute(panel, variable, periods=periods, log=log, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        colour = scene.colors[0]
        fig.add_box(
            x=x,
            lowerfence=data.p05,
            q1=data.q1,
            median=data.median,
            q3=data.q3,
            upperfence=data.p95,
            marker={"color": colour},
            line={"color": theme.muted, "width": 1.2},
            fillcolor=with_opacity(colour, 0.55),
            name=label("viz.interactive.median", scene.lang),
            hoverinfo="y",
            showlegend=False,
        )
        if data.outlier_value.size:
            fig.add_scatter(
                x=time_values(calendar, data.outlier_position),
                y=data.outlier_value,
                mode="markers",
                marker={"color": theme.muted, "size": 4, "opacity": 0.7},
                hovertemplate="%{x}<br>%{y:.4g}<extra></extra>",
                showlegend=False,
            )
        scene.hline(0.0, theme.ink)
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(
            title_text=label("viz.label.gd_y_log" if data.log else "viz.label.gd_y", scene.lang)
        )
        scene.note(label("viz.label.gd_note", scene.lang, n=data.n_outliers))
        scene.default_title = label(
            "viz.label.gd_title", scene.lang, name=data.variable, periods=data.periods
        )
        return fig


__all__ = ["growth_distribution"]
