"""``corr_over_time``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.corr_over_time`: the computation is the same
(``pyxtviz.data.corr_over_time``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.corr_over_time import corr_over_time as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("corr_over_time")
def corr_over_time(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    level: float = 0.95,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the correlation of ``x`` and ``y`` across the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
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
        Accepted for uniformity; the note names the line and the bars.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``level`` is not strictly between 0 and 1, or no period
        can give a correlation.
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
        data = compute(
            panel, cast("str", x), cast("str", y), level=level, time=time, lang=scene.lang
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        t = time_values(calendar, data.positions)
        colour = scene.colors[0]
        scene.hline(0.0, theme.ink, dash="solid", width=0.8)
        if np.isfinite(data.overall):
            scene.hline(float(data.overall), theme.muted, dash="dot")
        known = np.isfinite(data.low)
        fig.add_scatter(
            x=t,
            y=data.r,
            mode="lines+markers",
            line={"color": colour, "width": 1.2},
            marker={"size": 8, "line": {"color": theme.background, "width": 1}},
            error_y={
                "type": "data",
                "symmetric": False,
                "array": np.where(known, data.high - data.r, 0.0),
                "arrayminus": np.where(known, data.r - data.low, 0.0),
                "color": colour,
                "thickness": 2,
                "width": 0,
            },
            customdata=np.column_stack([data.low, data.high]),
            hovertemplate=(
                "%{x}<br>r %{y:.3f}<br>[%{customdata[0]:.3f}, %{customdata[1]:.3f}]<extra></extra>"
            ),
            showlegend=False,
        )
        fig.update_yaxes(range=[-1.05, 1.05], title_text=label("viz.label.cot_y", scene.lang))
        fig.update_xaxes(title_text=panel.time_name)
        scene.note(label("viz.label.cot_note", scene.lang, r=data.overall, level=100 * data.level))
        scene.default_title = label("viz.label.cot_title", scene.lang, x=data.x_name, y=data.y_name)
        return fig


__all__ = ["corr_over_time"]
