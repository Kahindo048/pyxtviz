"""``within_scatter_binned``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.within_scatter_binned`: the computation is the same
(``pyxtviz.data.within_scatter_binned``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.within_scatter_binned import BINS
from pyxtviz.data.relations.within_scatter_binned import within_scatter_binned as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("within_scatter_binned")
def within_scatter_binned(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    bins: int = BINS,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the binned scatter plot of the within deviations of ``y`` on those of ``x``.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    bins
        Number of groups, from 2 to 200 (default 20).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the dots.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``bins`` is not from 2 to 200, or too few rows can be used.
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
        data = compute(panel, cast("str", x), cast("str", y), bins=bins, time=time, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        colour = scene.colors[0]
        ends = np.array([np.min(data.x), np.max(data.x)])
        if np.isfinite(data.slope):
            fig.add_scatter(
                x=ends,
                y=data.intercept + data.slope * ends,
                mode="lines",
                line={"color": theme.ink, "width": 1.2},
                hoverinfo="skip",
                showlegend=False,
            )
        known = np.isfinite(data.y_se)
        fig.add_scatter(
            x=data.x,
            y=data.y,
            mode="markers",
            marker={"color": colour, "size": 9, "line": {"color": theme.background, "width": 1}},
            error_y={
                "type": "data",
                "array": np.where(known, 1.96 * np.nan_to_num(data.y_se), 0.0),
                "color": colour,
                "thickness": 1.5,
                "width": 0,
            },
            customdata=data.n,
            hovertemplate=(
                f"{data.x_name} %{{x:.4g}}<br>{data.y_name} %{{y:.4g}}"
                "<br>%{customdata} observations<extra></extra>"
            ),
            showlegend=False,
        )
        fig.update_xaxes(title_text=label("viz.label.wsb_x", scene.lang, name=data.x_name))
        fig.update_yaxes(title_text=label("viz.label.wsb_y", scene.lang, name=data.y_name))
        scene.note(
            label(
                "viz.label.wsb_note",
                scene.lang,
                bins=data.n.size,
                size=int(round(data.n_obs / data.n.size)),
                slope=data.slope,
                r=data.correlation,
            )
        )
        scene.default_title = label("viz.label.wsb_title", scene.lang, y=data.y_name, x=data.x_name)
        return fig


__all__ = ["within_scatter_binned"]
