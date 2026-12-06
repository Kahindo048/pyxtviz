"""``attrition``, interactive: units observed, entries and exits, and the survival of the units.

The plotly version of :func:`pyxtviz.attrition`: the same computation
(``pyxtviz.data.attrition``), the same arguments (``width`` and ``height`` in pixels instead of
``figsize``; there is no ``ax``).  What the screen adds: the period and the count under the
pointer, and zoom, with the periods of the two left panels moving together.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import Lang

from pyxtviz.data.structure.attrition import attrition as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("attrition")
def attrition(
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
    """Draw the units observed in each period, the entries and exits, and the survival curve.

    The left panels use the table by period of ``PanelData.attrition()``; the right panel is its
    Kaplan-Meier curve of the observed life of the units, where a unit still observed in the last
    period is censored and not counted as an exit.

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
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the flows are named on the panel.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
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
        blue, orange, aqua = (scene.colors[i % len(scene.colors)] for i in range(3))
        x = time_values(panel.calendar, data.positions)
        fig = scene.subplots(
            2,
            2,
            specs=[[{}, {"rowspan": 2}], [{}, None]],
            shared_xaxes="columns",
            horizontal_spacing=0.12,
            vertical_spacing=0.1,
        )
        fig.add_scatter(
            x=x,
            y=data.active,
            mode="lines",
            line={"color": blue, "width": 2},
            fill="tozeroy",
            fillcolor=with_opacity(blue, 0.12),
            name=label("viz.label.attr_active", scene.lang),
            hovertemplate="%{x}<br>%{y}<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        for flow, colour, key in (
            (data.entries, aqua, "viz.label.attr_entries"),
            (-data.exits, orange, "viz.label.attr_exits"),
        ):
            fig.add_bar(
                x=x,
                y=flow,
                marker={"color": colour, "opacity": 0.85},
                name=label(key, scene.lang),
                hovertemplate="%{x}<br>" + label(key, scene.lang) + " = %{y:d}<extra></extra>",
                showlegend=False,
                row=2,
                col=1,
            )
        fig.update_layout(barmode="relative", bargap=0.1)
        for key, y, colour, anchor in (
            ("viz.label.attr_entries", 0.93, aqua, "top"),
            ("viz.label.attr_exits", 0.07, orange, "bottom"),
        ):
            fig.add_annotation(
                text=label(key, scene.lang),
                xref="x domain",
                yref="y domain",
                x=0.5,
                y=y,
                yanchor=anchor,
                showarrow=False,
                font={"color": colour, "size": 12},
                row=2,
                col=1,
            )
        fig.add_scatter(
            x=data.steps,
            y=data.survival,
            mode="lines",
            line={"color": blue, "width": 2, "shape": "hv"},
            name=label("viz.label.attr_survival", scene.lang),
            hovertemplate="%{x}<br>%{y:.1%}<extra></extra>",
            showlegend=False,
            row=1,
            col=2,
        )
        fig.add_annotation(
            text=label("viz.label.attr_censored", scene.lang, n=data.n_censored),
            xref="x domain",
            yref="y domain",
            x=0.03,
            y=0.04,
            xanchor="left",
            yanchor="bottom",
            showarrow=False,
            font={"color": scene.theme.ink, "size": 11},
            row=1,
            col=2,
        )
        fig.update_yaxes(title_text=label("viz.label.attr_active", scene.lang), rangemode="tozero")
        fig.update_yaxes(title_text=label("viz.label.attr_flows", scene.lang), row=2, col=1)
        fig.update_xaxes(title_text=panel.time_name, row=2, col=1)
        fig.update_xaxes(title_text=label("viz.label.attr_life", scene.lang), dtick=1, row=1, col=2)
        fig.update_yaxes(
            title_text=label("viz.label.attr_survival", scene.lang),
            range=[0, 1.02],
            tickformat=".0%",
            row=1,
            col=2,
        )
        scene.height_for_rows(260, extra=60)
        return scene.fig


__all__ = ["attrition"]
