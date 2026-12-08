"""``t_distribution``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.t_distribution`: the computation is the same
(``pyxtviz.data.t_distribution``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.t_distribution import t_distribution as compute
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("t_distribution")
def t_distribution(
    panel: ExtendedPanelLike,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the number of units for each number of periods in which they are observed.

    Parameters
    ----------
    panel
        The declared panel.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the marks are named on the figure and need no legend.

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
        theme, fig = scene.theme, scene.fig
        wide = data.n_periods > 40  # many periods: bars side by side, without gaps
        fig.add_bar(
            x=data.observed,
            y=data.units,
            width=1.0 if wide else 0.7,
            marker={"color": scene.colors[0]},
            hovertemplate="%{x} periods: %{y} units<extra></extra>",
            showlegend=False,
        )
        marks: list[tuple[float, str, str, str, str, float]] = [
            (float(data.n_periods), "dash", theme.ink, "right", "viz.label.tdist_full", 0.97)
        ]
        if not data.balanced:  # the mean is the balanced case when the panel is balanced
            marks.append((data.t_mean, "dot", theme.muted, "left", "viz.label.tdist_mean", 0.89))
        for x, dash, colour, align, key, level in marks:
            scene.vline(x, colour, dash=dash, width=1.2, above=True)
            fig.add_annotation(
                text=label(key, scene.lang, n=data.n_periods, mean=data.t_mean),
                xref="x",
                yref="y domain",
                x=x + (-0.3 if align == "right" else 0.3),
                y=level,
                xanchor=align,
                yanchor="top",
                showarrow=False,
                font={"color": colour, "size": 12},
            )
        fig.add_annotation(
            text=label(
                "viz.label.tdist_measures",
                scene.lang,
                gamma=data.gamma,
                nu=data.nu,
                fill=100.0 * data.fill_rate,
            ),
            xref="x domain",
            yref="y domain",
            x=0.01,
            y=0.81,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        fig.update_yaxes(
            range=[0, float(np.max(data.units)) * 1.5],
            tickformat="d",
            title_text=label("viz.label.tdist_y", scene.lang),
        )
        fig.update_xaxes(
            range=[max(0.2, data.t_min - 1.5), data.n_periods + 0.8],
            tickformat="d",
            showgrid=False,
            title_text=label("viz.label.tdist_x", scene.lang),
        )
        scene.default_title = (
            label(
                "viz.label.tdist_balanced",
                scene.lang,
                n=data.n_units,
                periods=data.n_periods,
            )
            if data.balanced
            else label(
                "viz.label.tdist_title",
                scene.lang,
                n=data.n_units,
                low=data.t_min,
                high=data.t_max,
                periods=data.n_periods,
            )
        )
        return fig


__all__ = ["t_distribution"]
