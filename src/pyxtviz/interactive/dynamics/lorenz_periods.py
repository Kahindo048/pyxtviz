"""``lorenz_periods``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.lorenz_periods`: the computation is the same
(``pyxtviz.data.lorenz_periods``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.lorenz_periods import lorenz_periods as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("lorenz_periods")
def lorenz_periods(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the Lorenz curve of a variable across the units in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per period, in order.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the curves are named at their end.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the variable has negative values, or no period has enough units.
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
        data = compute(panel, variable, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        m = data.positions.size
        colours = group_colors(m, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        periods = calendar.labels(data.positions)
        fig.add_scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            line={"color": theme.ink, "width": 1.2, "dash": "dot"},
            hoverinfo="skip",
            showlegend=False,
        )
        for i in range(m):
            text = label(
                "viz.label.lor_curve", scene.lang, period=periods[i], gini=float(data.gini[i])
            )
            fig.add_scatter(
                x=data.population[i],
                y=data.share[i],
                mode="lines",
                name=text,
                line={"color": colours[i], "width": 2.4},
                hovertemplate="<b>%{fullData.name}</b><br>%{x:.1%} → %{y:.1%}<extra></extra>",
                showlegend=False,
            )
            fig.add_annotation(  # the names go in the empty corner under the curves
                text=text,
                xref="x domain",
                yref="y domain",
                x=0.98,
                y=0.04 + 0.07 * (m - 1 - i),
                xanchor="right",
                yanchor="bottom",
                showarrow=False,
                font={"color": colours[i], "size": 12},
            )
        fig.update_xaxes(range=[0, 1], title_text=label("viz.label.lor_x", scene.lang))
        fig.update_yaxes(
            range=[0, 1],
            scaleanchor="x",
            scaleratio=1,
            title_text=label("viz.label.lor_y", scene.lang),
        )
        scene.height_for_rows(round(theme.panel_height * 1.15 * PIXELS_PER_INCH), extra=0)
        scene.note(label("viz.label.lor_note", scene.lang, shown=m, n=data.n_periods))
        scene.default_title = label("viz.label.lor_title", scene.lang, name=data.variable)
        return fig


__all__ = ["lorenz_periods"]
