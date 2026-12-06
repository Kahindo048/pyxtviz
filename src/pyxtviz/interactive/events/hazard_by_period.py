"""``hazard_by_period``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.hazard_by_period`: the computation is the same
(``pyxtviz.data.hazard_by_period``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import Lang

from pyxtviz.data.events.hazard_by_period import hazard_by_period as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("hazard_by_period")
def hazard_by_period(
    panel: Any,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the share of the units observed that enter and leave in each period.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the
        entries and the exits.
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
        If ``panel`` is not a ``PanelData``.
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
        data = compute(panel, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        for rate, count, colour, symbol, dash, key in (
            (data.entry_rate, data.entries, first, "circle", "solid", "viz.label.hz_entry"),
            (data.exit_rate, data.exits, second, "square", "dash", "viz.label.hz_exit"),
        ):
            fig.add_scatter(
                x=x,
                y=rate,
                mode="lines+markers",
                line={"color": colour, "width": 2, "dash": dash},
                marker={"symbol": symbol, "size": 7},
                name=label(key, scene.lang),
                customdata=np.column_stack([count, data.active]),
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>%{x}<br>%{y:.1%}"
                    "<br>%{customdata[0]} of %{customdata[1]} active units<extra></extra>"
                ),
                showlegend=False,
            )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(
            rangemode="tozero",
            tickformat=".0%",
            title_text=label("viz.label.hz_ylabel", scene.lang),
        )
        scene.end_labels(
            x,
            [data.entry_rate, data.exit_rate],
            [label("viz.label.hz_entry", scene.lang), label("viz.label.hz_exit", scene.lang)],
            [first, second],
        )
        fig.add_annotation(
            text=label(
                "viz.label.hz_note",
                scene.lang,
                entry=data.pooled_entry_rate,
                leave=data.pooled_exit_rate,
            ),
            xref="paper",
            yref="paper",
            x=0,
            y=-0.2,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.default_title = label("viz.label.hz_title", scene.lang)
        return fig


__all__ = ["hazard_by_period"]
