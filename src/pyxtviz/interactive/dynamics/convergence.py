"""``convergence``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.convergence`: the computation is the same
(``pyxtviz.data.convergence``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.convergence import convergence as compute
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("convergence")
def convergence(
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
    """Draw the average growth of each unit against its initial level.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (positive values); when omitted, the first numeric variable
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the points.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note gives the line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the variable has values that are not positive, or fewer than 5 units can be drawn.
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
        theme, fig = scene.theme, scene.fig
        scene.cloud(
            data.initial,
            data.growth,
            scene.colors[0],
            f"{data.variable} = %{{x:.4g}}<br>%{{y:.4g}}<extra></extra>",
        )
        ends = np.array([np.min(data.initial), np.max(data.initial)])
        fig.add_scatter(
            x=ends,
            y=data.intercept + data.beta * ends,
            mode="lines",
            line={"color": theme.ink, "width": 2},
            hoverinfo="skip",
            showlegend=False,
        )
        scene.hline(0.0, theme.grid, dash="solid")
        fig.update_xaxes(title_text=label("viz.label.conv_x", scene.lang, name=data.variable))
        fig.update_yaxes(title_text=label("viz.label.conv_y", scene.lang))
        scene.note(
            label(
                "viz.label.conv_note",
                scene.lang,
                beta=data.beta,
                se=data.std_error,
                r2=data.r_squared,
                n=data.n_units,
                total=data.n_total,
            )
        )
        scene.default_title = label(
            "viz.label.conv_title",
            scene.lang,
            name=data.variable,
            verdict=label(
                "viz.label.conv_converge" if data.converges else "viz.label.conv_diverge",
                scene.lang,
            ),
        )
        return fig


__all__ = ["convergence"]
