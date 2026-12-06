"""``balance_cost``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.balance_cost`: the computation is the same
(``pyxtviz.data.balance_cost``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import Lang

from pyxtviz.data.structure.balance_cost import balance_cost as compute
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("balance_cost")
def balance_cost(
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
    """Draw the cost of balancing: the minimum-length rule and the balanced windows.

    Left: units and observations kept when only units with at least ``k`` observations stay (the
    panel is still unbalanced).  Right: the best window of consecutive periods of each length,
    which gives a balanced panel; the largest balanced block (most observations) is marked.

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
        Accepted for uniformity; the curves are named on the left panel.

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
        theme = scene.theme
        blue, orange = (scene.colors[i % len(scene.colors)] for i in range(2))
        fig = scene.subplots(
            1,
            2,
            shared_yaxes=True,
            subplot_titles=[
                label("viz.label.cost_thresholds", scene.lang),
                label("viz.label.cost_windows", scene.lang),
            ],
            horizontal_spacing=0.06,
        )
        for values, key, colour in (
            (data.units_share, "viz.label.cost_units", blue),
            (data.obs_share, "viz.label.cost_obs", orange),
        ):
            fig.add_scatter(
                x=data.k,
                y=values,
                mode="lines",
                name=label(key, scene.lang),
                line={"color": colour, "width": 2.2, "shape": "hv"},
                hovertemplate="%{fullData.name}<br>k = %{x}<br>%{y:.1%}<extra></extra>",
                showlegend=False,
                row=1,
                col=1,
            )
        for values, key, colour in (
            (data.window_units_share, "viz.label.cost_units", blue),
            (data.window_obs_share, "viz.label.cost_obs", orange),
        ):
            fig.add_scatter(
                x=data.lengths,
                y=values,
                mode="lines",
                name=label(key, scene.lang),
                line={"color": colour, "width": 2.2},
                hovertemplate="%{fullData.name}<br>%{x} periods<br>%{y:.1%}<extra></extra>",
                showlegend=False,
                row=1,
                col=2,
            )
        fig.add_scatter(
            x=[data.block_periods],
            y=[data.block_share],
            mode="markers",
            marker={"color": theme.ink, "size": 8, "line": {"color": theme.background, "width": 1}},
            hoverinfo="skip",
            showlegend=False,
            row=1,
            col=2,
        )
        scene.corner_note(
            label(
                "viz.label.cost_largest",
                scene.lang,
                units=data.block_units,
                periods=data.block_periods,
            ),
            row=1,
            col=2,
        )
        end = float(data.k[-1])
        for key, y, colour in (
            ("viz.label.cost_units", 0.06, blue),
            ("viz.label.cost_obs", 0.0, orange),
        ):
            fig.add_annotation(
                text=label(key, scene.lang),
                xref="x",
                yref="y",
                x=end * 0.55,
                y=y,
                xanchor="left",
                yanchor="bottom",
                showarrow=False,
                font={"color": colour, "size": 12},
                row=1,
                col=1,
            )
        fig.update_xaxes(dtick=1, row=1, col=1, title_text=label("viz.label.cost_k", scene.lang))
        fig.update_xaxes(title_text=label("viz.label.cost_length", scene.lang), row=1, col=2)
        fig.update_yaxes(
            range=[0, 1.03],
            tickformat=".0%",
            title_text=label("viz.label.cost_share", scene.lang),
            row=1,
            col=1,
        )
        fig.update_annotations(selector={"showarrow": False, "yref": "paper"}, font={"size": 12})
        return fig


__all__ = ["balance_cost"]
