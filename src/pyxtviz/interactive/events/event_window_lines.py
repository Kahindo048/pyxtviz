"""``event_window_lines``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.event_window_lines`: the computation is the same
(``pyxtviz.data.event_window_lines``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.event_window_lines import DEFAULT_WINDOW
from pyxtviz.data.events.event_window_lines import event_window_lines as compute
from pyxtviz.interactive._canvas import (
    HOVER_TEXT,
    WEBGL_FROM,
    join_lines,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("event_window_lines")
def event_window_lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the variable around the event of each treated unit, and the mean of all of them.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    window
        ``(start, end)`` in periods from the event, ``start <= 0 <= end`` (default ``(-5, 5)``);
        an end ``None`` goes as far as the data, ``window=None`` takes the whole span.
    rebase
        Subtract from each unit its own mean over the periods before the event (units with no
        such observation are left out, and the figure says so).
    units
        Labels of the treated units to draw instead of all of them, or one of ``"top"``,
        ``"bottom"`` and ``"most_varying"``.
    sample
        Treated units drawn when more are treated (a random sample fixed by ``seed``; default 200).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (a unit never treated has no line).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the mean.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the mean and the event are named on the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If both or neither of ``indicator`` and ``event_period`` are given, ``window`` is invalid,
        no unit has an event or is observed in the window.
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
            indicator=indicator,
            event_period=event_period,
            window=window,
            rebase=rebase,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        grey_lines: list[tuple[Any, Any, str]] = []
        for line in data.lines:
            steps, values = line.broken()
            x = steps.astype(float)
            if line.code in marked:
                continue
            if x.size:
                grey_lines.append((x, values, str(line.label)))
        grey_x, grey_y, grey_text = join_lines(grey_lines)
        if grey_x:
            trace = fig.add_scattergl if len(grey_x) >= WEBGL_FROM else fig.add_scatter
            trace(
                x=grey_x,
                y=grey_y,
                text=grey_text,
                mode="lines",
                line={"color": theme.grey, "width": 1},
                opacity=0.5 if len(grey_lines) < 200 else 0.3,
                hovertemplate=HOVER_TEXT,
                connectgaps=False,
                name="",
                showlegend=False,
            )
        for line in data.lines:
            if line.code not in marked:
                continue
            steps, values = line.broken()
            x = steps.astype(float)
            colour = scene.colors[(1 + marked[line.code]) % len(scene.colors)]
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                line={"color": colour, "width": 2.2},
                text=[str(line.label)] * len(x),
                hovertemplate=HOVER_TEXT,
                name=str(line.label),
                showlegend=False,
            )
            scene.end_label(x, values, str(line.label), colour)
        x_mean = data.steps.astype(float)
        mean_name = label("viz.label.ew_mean", scene.lang, n=data.n_treated)
        fig.add_scatter(
            x=x_mean,
            y=data.mean,
            mode="lines",
            line={"color": scene.colors[0], "width": 3},
            name=mean_name,
            customdata=data.count,
            hovertemplate="<b>%{fullData.name}</b><br>step %{x:.0f}<br>%{y:.4g}<extra></extra>",
            showlegend=False,
        )
        observed = np.flatnonzero(~np.isnan(np.asarray(data.mean, dtype=float)))
        if observed.size:
            last = int(observed[-1])
            fig.add_annotation(
                x=float(x_mean[last]),
                y=float(data.mean[last]),
                text=mean_name,
                showarrow=False,
                xanchor="left",
                xshift=4,
                bgcolor=theme.background,
                opacity=0.9,
                font={"color": scene.colors[0], "size": 12},
            )
        scene.vline(0.0, theme.muted, dash="dot")
        fig.add_annotation(
            text=label("viz.label.ew_event", scene.lang),
            x=0.0,
            y=1.0,
            xref="x",
            yref="y domain",
            xanchor="left",
            yanchor="top",
            xshift=3,
            yshift=-3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        if rebase:
            scene.hline(0.0, theme.muted, dash="solid", width=0.6)
        fig.update_xaxes(title_text=label("viz.label.ew_xlabel", scene.lang, event=data.event))
        fig.update_yaxes(
            title_text=label("viz.label.ew_ylabel_rebased", scene.lang, name=data.variable)
            if rebase
            else data.variable
        )
        notes = [
            sample_note(len(data.lines), data.n_treated, data.selection.seed, scene.lang),
            label("viz.label.ew_dropped", scene.lang, n=data.n_dropped) if data.n_dropped else "",
        ]
        scene.corner_note("; ".join(text for text in notes if text))
        scene.default_title = label(
            "viz.label.ew_title", scene.lang, name=data.variable, n=data.n_treated
        )
        return fig


__all__ = ["event_window_lines"]
