"""``time_effects``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.time_effects`: the computation is the same
(``pyxtviz.data.time_effects``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.time_effects import time_effects as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("time_effects")
def time_effects(
    panel: ExtendedPanelLike,
    variable: str | None = None,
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
    """Draw the average deviation from the unit mean in each period, with its interval.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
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
        Accepted for uniformity; the note names the bars.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or no unit is observed twice.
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
        data = compute(panel, variable, level=level, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        colour = scene.colors[0]
        scene.hline(0.0, theme.ink, dash="solid", width=0.8)
        known = np.isfinite(data.low)
        fig.add_scatter(
            x=x,
            y=data.effect,
            mode="lines+markers",
            name=label("viz.label.te_y", scene.lang),
            line={"color": colour, "width": 1.2},
            opacity=0.9,
            marker={"size": 8, "line": {"color": theme.background, "width": 1}},
            error_y={
                "type": "data",
                "symmetric": False,
                "array": np.where(known, data.high - data.effect, 0.0),
                "arrayminus": np.where(known, data.effect - data.low, 0.0),
                "color": colour,
                "thickness": 2,
                "width": 0,
            },
            hovertemplate="%{x}<br>effect %{y:.4g}<extra></extra>",
            showlegend=False,
        )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=label("viz.label.te_y", scene.lang))
        scene.note(label("viz.label.te_note", scene.lang, n=data.n_units, level=100 * data.level))
        scene.default_title = label("viz.label.te_title", scene.lang, name=data.variable)
        return fig


__all__ = ["time_effects"]
