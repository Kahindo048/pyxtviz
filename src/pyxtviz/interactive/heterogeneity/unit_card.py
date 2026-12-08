"""``unit_card``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.unit_card`: the computation is the same
(``pyxtviz.data.unit_card``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.unit_card import unit_card as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("unit_card")
def unit_card(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    unit: Any = None,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the card of one unit: trajectory, position among the units and gaps.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    unit
        Required: the label of the unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colours are the unit and
        the rest of the panel.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the panels are named.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``unit`` is not given or not in the panel, or has no value in the window.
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
        data = compute(panel, variable, unit=unit, time=time, lang=scene.lang)
        calendar, theme = panel.calendar, scene.theme
        k = len(data.missing_names)
        fig = scene.subplots(
            1,
            3,
            column_widths=[2.0, 1.2, 1.4],
            horizontal_spacing=0.09,
            subplot_titles=[
                label("viz.label.card_trajectory", scene.lang),
                label("viz.label.card_position", scene.lang, pct=100 * data.percentile),
                label("viz.label.card_gaps", scene.lang, span=data.span),
            ],
        )
        scene.height_for_rows(
            round(max(theme.panel_height, 1.6 + 0.22 * k) * PIXELS_PER_INCH), extra=0
        )
        mine, rest = scene.colors[0], scene.colors[1 % len(scene.colors)]
        # the trajectory over the quartiles of everyone
        x_band = time_values(calendar, data.band_positions)
        scene.band(x_band, data.q1, data.q3, theme.grey, opacity=0.4, row=1, col=1)
        fig.add_scatter(
            x=x_band,
            y=data.median,
            mode="lines",
            line={"color": theme.muted, "width": 1.4, "dash": "dash"},
            name=label("viz.interactive.median", scene.lang),
            hovertemplate="median of the units<br>%{x}<br>%{y:.4g}<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.add_scatter(
            x=time_values(calendar, data.positions),
            y=data.values,
            mode="lines+markers",
            line={"color": mine, "width": 2.6},
            marker={"size": 5},
            name=str(data.unit),
            hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.update_yaxes(title_text=data.variable, row=1, col=1)
        # the place among the units
        fig.add_bar(
            x=data.edges[:-1],
            y=data.counts,
            width=np.diff(data.edges),
            offset=0,
            marker={
                "color": with_opacity(rest, 0.6),
                "line": {"color": theme.background, "width": 0.4},
            },
            customdata=data.edges[1:],
            hovertemplate="%{x:.4g} to %{customdata:.4g}<br>%{y} units<extra></extra>",
            showlegend=False,
            row=1,
            col=2,
        )
        scene.vline(float(data.mean), mine, width=2.5, row=1, col=2, above=True)
        fig.update_xaxes(title_text=data.variable, row=1, col=2)
        fig.update_yaxes(title_text=label("viz.label.card_units", scene.lang), row=1, col=2)
        fig.update_layout(bargap=0)
        # the gaps
        fig.add_bar(
            x=100 * data.missing_share,
            y=list(data.missing_names),
            orientation="h",
            marker={"color": mine},
            customdata=data.missing_count,
            hovertemplate="%{y}<br>%{x:.1f} % missing (%{customdata} periods)<extra></extra>",
            showlegend=False,
            row=1,
            col=3,
        )
        fig.update_xaxes(
            range=[0, 100], title_text=label("viz.label.card_share", scene.lang), row=1, col=3
        )
        fig.update_yaxes(autorange="reversed", showgrid=False, row=1, col=3)
        scene.default_title = label(
            "viz.label.card_title", scene.lang, unit=data.unit, name=data.variable
        )
        return fig


__all__ = ["unit_card"]
