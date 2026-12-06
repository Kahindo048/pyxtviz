"""``dispersion_over_time``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.dispersion_over_time`: the computation is the same
(``pyxtviz.data.dispersion_over_time``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.dispersion_over_time import dispersion_over_time as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    HOVER,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("dispersion_over_time")
def dispersion_over_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    measure: Literal["sd", "cv", "log_sd"] = "sd",
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the dispersion of a variable across the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    measure
        ``"sd"`` (standard deviation, default), ``"cv"`` (coefficient of variation, a positive
        mean needed) or ``"log_sd"`` (standard deviation of the logarithm, positive values
        needed).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the line.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the dashed line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``measure`` is unknown, the variable is not positive where needed, or no period has
        enough units.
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
        data = compute(panel, variable, measure=measure, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        if np.isfinite(data.slope):
            ends = np.array([data.positions[0], data.positions[-1]])
            fig.add_scatter(
                x=time_values(calendar, ends),
                y=data.intercept + data.slope * ends,
                mode="lines",
                line={"color": theme.ink, "width": 1.5, "dash": "dash"},
                hoverinfo="skip",
                showlegend=False,
            )
        name = label(f"viz.label.dot_{data.measure}", scene.lang)
        fig.add_scatter(
            x=x,
            y=data.dispersion,
            mode="lines+markers",
            name=name,
            line={"color": scene.colors[0], "width": 2.4},
            marker={"size": 7},
            hovertemplate=HOVER,
            showlegend=False,
        )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=name, rangemode="tozero")
        if np.isfinite(data.slope) and np.isfinite(data.change):
            scene.note(
                label("viz.label.dot_note", scene.lang, slope=data.slope, change=data.change)
            )
        scene.default_title = label("viz.label.dot_title", scene.lang, name=data.variable)
        return fig


__all__ = ["dispersion_over_time"]
