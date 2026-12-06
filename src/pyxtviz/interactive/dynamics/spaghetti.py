"""``spaghetti``, interactive: every trajectory, the median band and some units in colour (plotly).

The plotly version of :func:`pyxtviz.spaghetti`: the same computation
(``pyxtviz.data.spaghetti``), the same arguments (``width`` and ``height`` in pixels instead of
``figsize``; there is no ``ax``).  What the screen adds: the name of a unit and its value when the
pointer is over a grey line, and zoom.  The grey lines are one single trace, so that hundreds of
units stay light to draw (from 20 000 points on, the browser draws them with WebGL).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.spaghetti import spaghetti as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go

#: From this many points, the grey lines are drawn by the graphics card (``Scattergl``).
WEBGL_FROM = 20_000
_HOVER = "<b>%{text}</b><br>%{x}<br>%{y:.4g}<extra></extra>"


@register_interactive("spaghetti")
def spaghetti(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the trajectory of every unit, the median band and some units in colour.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of all of them, or one of ``"top"``, ``"bottom"``
        (highest and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 500).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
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
        Accepted for uniformity; the band is named on the figure.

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
        data = compute(
            panel,
            variable,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        calendar, theme_in_use, fig = panel.calendar, scene.theme, scene.fig
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        grey_x: list[Any] = []
        grey_y: list[Any] = []
        grey_text: list[Any] = []
        coloured = []
        n_grey = 0
        for line in data.lines:
            positions, values = line.broken()
            x = time_values(calendar, positions)
            if line.code in marked:
                coloured.append((line, x, values, marked[line.code]))
            elif len(x):
                n_grey += 1
                grey_x += [
                    *x.tolist(),
                    None,
                ]  # None cuts the line: one trace for all the grey units
                grey_y += [*np.asarray(values, dtype=float).tolist(), None]
                grey_text += [str(line.label)] * (len(x) + 1)
        if grey_x:
            trace = fig.add_scattergl if len(grey_x) >= WEBGL_FROM else fig.add_scatter
            trace(
                x=grey_x,
                y=grey_y,
                text=grey_text,
                mode="lines",
                line={"color": theme_in_use.grey, "width": 1},
                opacity=0.4 if n_grey < 200 else 0.25,
                hovertemplate=_HOVER,
                connectgaps=False,
                name="",
                showlegend=False,
            )
        x_band = time_values(calendar, data.positions)
        scene.band(x_band, data.q1, data.q3, theme_in_use.ink, opacity=0.16)
        fig.add_scatter(
            x=x_band,
            y=data.median,
            mode="lines",
            line={"color": theme_in_use.ink, "width": 2.4},
            name=label("viz.label.sp_median", scene.lang),
            hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>",
            showlegend=False,
        )
        for line, x, values, rank in coloured:
            colour = scene.colors[(1 + rank) % len(scene.colors)]
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                line={"color": colour, "width": 2.2},
                text=[str(line.label)] * len(x),
                hovertemplate=_HOVER,
                name=str(line.label),
                showlegend=False,
            )
            scene.end_label(x, values, str(line.label), colour)
        first = np.flatnonzero(~np.isnan(np.asarray(data.median, dtype=float)))
        if first.size:  # the median is named at its first point
            fig.add_annotation(
                text=label("viz.label.sp_median", scene.lang),
                x=x_band[int(first[0])],
                y=float(data.median[int(first[0])]),
                xanchor="left",
                yanchor="bottom",
                yshift=4,
                showarrow=False,
                font={"color": theme_in_use.ink, "size": 12},
            )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=data.variable)
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            )
        )
        return scene.fig


__all__ = ["spaghetti"]
