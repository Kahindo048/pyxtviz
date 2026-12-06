"""``acf_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.acf_by_unit`: the computation is the same
(``pyxtviz.data.acf_by_unit``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.acf_by_unit import acf_by_unit as compute
from pyxtviz.interactive._canvas import (
    HOVER_TEXT,
    join_lines,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("acf_by_unit")
def acf_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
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
    """Draw the autocorrelation of a variable, overall and for each of some units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    max_lag
        Largest lag, from 1 to 40 (default 8).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units drawn (default 30).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in colour (at most three).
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
        Accepted for uniformity; the note names the bars and the lines.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``max_lag`` is not from 1 to 40 or no pair of rows can be formed.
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
            max_lag=max_lag,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        lags = data.lags.astype(float)
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = scene.colors
        codes = data.selection.codes.tolist()
        scene.band(lags, -data.band, data.band, theme.grey, opacity=0.35)
        scene.hline(0.0, theme.ink, dash="solid", width=0.8)
        grey = [
            (lags, data.by_unit[row], str(data.labels[row]))
            for row, code in enumerate(codes)
            if code not in marked
        ]
        if grey:
            grey_x, grey_y, grey_text = join_lines(grey)
            fig.add_scatter(
                x=grey_x,
                y=grey_y,
                text=grey_text,
                mode="lines",
                line={"color": theme.muted, "width": 1},
                opacity=0.5,
                hovertemplate=HOVER_TEXT,
                name="",
                showlegend=False,
            )
        fig.add_bar(
            x=lags,
            y=np.nan_to_num(data.overall),
            width=0.5,
            marker={"color": colours[0]},
            name=label("viz.interactive.mean", scene.lang),
            hovertemplate="lag %{x:.0f}<br>%{y:.3f}<extra></extra>",
            showlegend=False,
        )
        for row, code in enumerate(codes):
            if code not in marked:
                continue
            colour = colours[(1 + marked[code]) % len(colours)]
            fig.add_scatter(
                x=lags,
                y=data.by_unit[row],
                mode="lines+markers",
                name=str(data.labels[row]),
                line={"color": colour, "width": 2.2},
                marker={"size": 5},
                hovertemplate="<b>%{fullData.name}</b><br>lag %{x:.0f}<br>%{y:.3f}<extra></extra>",
                showlegend=False,
            )
            scene.end_label(lags, data.by_unit[row], str(data.labels[row]), colour)
        fig.update_xaxes(
            tickmode="array",
            tickvals=list(lags),
            title_text=label("viz.label.acf_x", scene.lang),
        )
        fig.update_yaxes(range=[-1.05, 1.05], title_text=label("viz.label.acf_y", scene.lang))
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.08,
        )
        scene.note(label("viz.label.acf_note", scene.lang))
        scene.default_title = label("viz.label.acf_title", scene.lang, name=data.variable)
        return fig


__all__ = ["acf_by_unit"]
