"""``slope_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.slope_by_unit`: the computation is the same
(``pyxtviz.data.slope_by_unit``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.slope_by_unit import slope_by_unit as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("slope_by_unit")
def slope_by_unit(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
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
    """Draw the histogram of the slope of ``y`` on ``x`` of each unit.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes of each unit's fit (required).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the three lines.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, or fewer than 5 units have a slope.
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
        data = compute(panel, cast("str", x), cast("str", y), time=time, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        fig.add_bar(
            x=data.edges[:-1],
            y=data.counts,
            width=np.diff(data.edges),
            offset=0,
            marker={"color": scene.colors[0], "line": {"color": theme.background, "width": 0.5}},
            customdata=data.edges[1:],
            hovertemplate="slope %{x:.3g} to %{customdata:.3g}<br>%{y} units<extra></extra>",
            showlegend=False,
        )
        marks = (
            (data.median, "solid", theme.ink),
            (data.within, "dash", scene.colors[1 % len(scene.colors)]),
            (data.pooled, "dot", theme.muted),
        )
        for value, dash, colour in marks:
            if np.isfinite(value):
                scene.vline(float(value), colour, dash=dash, width=1.8, above=True)
        fig.update_layout(bargap=0)
        fig.update_xaxes(
            title_text=label("viz.label.sbu_x", scene.lang, y=data.y_name, x=data.x_name)
        )
        fig.update_yaxes(title_text=label("viz.label.sbu_y", scene.lang))
        beyond = data.n_below + data.n_above
        scene.note(
            label(
                "viz.label.sbu_lines",
                scene.lang,
                median=data.median,
                within=data.within,
                pooled=data.pooled,
            )
            + "<br>"
            + label(
                "viz.label.sbu_note",
                scene.lang,
                n=data.n_units,
                total=data.n_total,
                positive=100 * data.share_positive,
                beyond=label("viz.label.sbu_beyond", scene.lang, n=beyond) if beyond else "",
            )
        )
        scene.default_title = label("viz.label.slu_title", scene.lang, y=data.y_name, x=data.x_name)
        return fig


__all__ = ["slope_by_unit"]
