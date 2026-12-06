"""``violin_by_period``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.violin_by_period`: the computation is the same
(``pyxtviz.data.violin_by_period``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.violin_by_period import MAX_KDE
from pyxtviz.data.distributions.violin_by_period import violin_by_period as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    join_lines,
    open_scene,
    with_opacity,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("violin_by_period")
def violin_by_period(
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
    """Draw the distribution of a variable in each period as a violin.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (``"D.x"``); when omitted, the first numeric variable that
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
        Accepted for uniformity; the note under the axes says how to read the violins.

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
        spacing = np.min(np.diff(x)) if x.size > 1 else 1
        peak = float(np.nanmax(data.density)) if np.isfinite(data.density).any() else 1.0
        half = 0.46 * data.density / peak  # the widest violin nearly touches its neighbours
        shapes: list[tuple[Any, Any, str]] = []
        for i in range(x.size):
            shape = half[i]
            if not np.isfinite(shape).any():
                continue
            keep = np.isfinite(shape)
            offset = spacing * shape[keep]
            outline_x = np.concatenate([x[i] + offset, (x[i] - offset)[::-1]])
            outline_y = np.concatenate([data.grid[keep], data.grid[keep][::-1]])
            shapes.append((outline_x, outline_y, str(i)))
        px, py, _ = join_lines(shapes)
        colour = scene.colors[0]
        fig.add_scatter(
            x=px,
            y=py,
            mode="lines",
            fill="toself",
            fillcolor=with_opacity(colour, 0.5),
            line={"color": colour, "width": 1},
            hoverinfo="skip",
            showlegend=False,
        )
        bars = join_lines(
            (np.array([x[i], x[i]]), np.array([data.q1[i], data.q3[i]]), "") for i in range(x.size)
        )
        fig.add_scatter(
            x=bars[0],
            y=bars[1],
            mode="lines",
            line={"color": theme.ink, "width": 4},
            hoverinfo="skip",
            showlegend=False,
        )
        fig.add_scatter(
            x=x,
            y=data.median,
            mode="markers",
            marker={
                "color": theme.background,
                "size": 7,
                "line": {"color": theme.ink, "width": 1.5},
            },
            customdata=np.column_stack([data.q1, data.q3, data.n_obs]),
            hovertemplate="%{x}<br>median %{y:.4g}<br>quartiles %{customdata[0]:.4g} to "
            "%{customdata[1]:.4g}<br>%{customdata[2]:.0f} observations<extra></extra>",
            showlegend=False,
        )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=data.variable)
        note = label("viz.label.vp_note", scene.lang)
        if int(np.max(data.n_obs)) > MAX_KDE:
            note += label("viz.label.vp_sampled", scene.lang, n=MAX_KDE)
        scene.note(note)
        scene.default_title = label("viz.label.vp_title", scene.lang, name=data.variable)
        return fig


__all__ = ["violin_by_period"]
