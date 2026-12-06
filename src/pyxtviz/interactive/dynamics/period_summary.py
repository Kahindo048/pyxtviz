"""``period_summary``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.period_summary`: the computation is the same
(``pyxtviz.data.period_summary``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.period_summary import period_summary as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    HOVER,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("period_summary")
def period_summary(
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
    """Draw the median, the mean and two percentile bands of a variable by period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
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
        Accepted for uniformity; the lines are named on the figure and the note names the bands.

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
        data = compute(panel, variable, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        colour = scene.colors[0]
        scene.band(x, data.p05, data.p95, colour, opacity=0.12)
        scene.band(x, data.q1, data.q3, colour, opacity=0.26)
        median, mean = (
            label("viz.label.ps_median", scene.lang),
            label("viz.label.ps_mean", scene.lang),
        )
        for values, name, tint, dash, size in (
            (data.median, median, colour, "solid", 2.6),
            (data.mean, mean, theme.ink, "dash", 2.0),
        ):
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                name=name,
                line={"color": tint, "width": size, "dash": dash},
                hovertemplate=HOVER,
                showlegend=False,
            )
        last = int(np.flatnonzero(np.isfinite(data.median))[-1])  # a period with a value
        above = 9 if data.mean[last] >= data.median[last] else -9  # the two names do not overlap
        scene.end_label(x, data.median, median, colour, yshift=-above)
        scene.end_label(x, data.mean, mean, theme.ink, yshift=above)
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=data.variable)
        scene.note(label("viz.label.ps_note", scene.lang))
        scene.default_title = label("viz.label.ps_title", scene.lang, name=data.variable)
        return fig


__all__ = ["period_summary"]
