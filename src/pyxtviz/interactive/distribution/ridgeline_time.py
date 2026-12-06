"""``ridgeline_time``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.ridgeline_time`: the computation is the same
(``pyxtviz.data.ridgeline_time``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.ridgeline_time import ridgeline_time as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.distribution.ridgeline_time import _OVERLAP
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("ridgeline_time")
def ridgeline_time(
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
    """Draw the density of a variable in each period as overlapping ridges.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour fills the ridges.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the periods are named on the left.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If no period has enough values for a density.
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
        k = data.positions.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.6 + 0.3 * k) * PIXELS_PER_INCH), extra=0
        )
        scale = _OVERLAP / float(np.max(data.density))
        colour = scene.colors[0]
        periods = [str(p) for p in calendar.labels(data.positions)]
        invisible = {"color": "rgba(0,0,0,0)", "width": 0}
        for i in range(k):
            base = -float(i)  # the earliest period on top, drawn first so later ridges cover it
            fig.add_scatter(
                x=data.grid,
                y=np.full(data.grid.size, base),
                mode="lines",
                line=invisible,
                hoverinfo="skip",
                showlegend=False,
            )
            fig.add_scatter(
                x=data.grid,
                y=base + scale * data.density[i],
                mode="lines",
                name=periods[i],
                fill="tonexty",
                fillcolor=colour,
                line={"color": theme.ink, "width": 1},
                hovertemplate=f"<b>%{{fullData.name}}</b><br>{data.variable} = %{{x:.4g}}"
                "<extra></extra>",
                showlegend=False,
            )
            fig.add_scatter(
                x=[data.median[i]] * 2,
                y=[base, base + 0.35],
                mode="lines",
                line={"color": theme.background, "width": 2},
                hoverinfo="skip",
                showlegend=False,
            )
        fig.update_yaxes(
            range=[-(k - 1) - 0.3, _OVERLAP + 0.3],
            tickmode="array",
            tickvals=[-float(i) for i in range(k)],
            ticktext=periods,
            showgrid=False,
            title_text=panel.time_name,
        )
        fig.update_xaxes(
            range=[float(data.grid[0]), float(data.grid[-1])], title_text=data.variable
        )
        note = label("viz.label.rt_note", scene.lang, shown=k, n=data.n_periods, h=data.bandwidth)
        if data.n_sparse:
            note += label("viz.label.rt_sparse", scene.lang, n=data.n_sparse)
        scene.note(note)
        scene.default_title = label("viz.label.rt_title", scene.lang, name=data.variable)
        return fig


__all__ = ["ridgeline_time"]
