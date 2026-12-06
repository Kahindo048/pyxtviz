"""``index_rebased``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.index_rebased`: the computation is the same
(``pyxtviz.data.index_rebased``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.index_rebased import BASE
from pyxtviz.data.dynamics.index_rebased import index_rebased as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    HOVER,
    HOVER_TEXT,
    join_lines,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("index_rebased")
def index_rebased(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    base: Any = None,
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
    """Draw each unit's variable as an index relative to a base period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    base
        The base period, as a value of the time variable (a year, a date); default: the first
        period of the window.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 30).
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
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the thick line and the band.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the base period is outside the window or no unit has a usable value in it.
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
            base=base,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = scene.colors
        rows = range(data.index.shape[0])
        grey = [
            (x, data.index[r], str(data.labels[r]))
            for r in rows
            if int(data.codes[r]) not in marked
        ]
        grey_x, grey_y, grey_text = join_lines(grey)
        if grey:
            fig.add_scatter(
                x=grey_x,
                y=grey_y,
                text=grey_text,
                mode="lines",
                line={"color": theme.grey, "width": 1},
                opacity=0.7,
                hovertemplate=HOVER_TEXT,
                name="",
                showlegend=False,
            )
        scene.band(x, data.q1, data.q3, colours[0], opacity=0.2)
        fig.add_scatter(
            x=x,
            y=data.median,
            mode="lines",
            name=label("viz.interactive.median", scene.lang),
            line={"color": colours[0], "width": 2.8},
            hovertemplate=HOVER,
            showlegend=False,
        )
        for r in rows:
            code = int(data.codes[r])
            if code not in marked:
                continue
            colour = colours[(1 + marked[code]) % len(colours)]
            fig.add_scatter(
                x=x,
                y=data.index[r],
                mode="lines",
                name=str(data.labels[r]),
                line={"color": colour, "width": 2.2},
                hovertemplate=HOVER,
                showlegend=False,
            )
            scene.end_label(x, data.index[r], str(data.labels[r]), colour)
        scene.hline(BASE, theme.ink)
        scene.vline(
            time_values(calendar, np.array([data.base_position]))[0], theme.muted, width=0.8
        )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(title_text=label("viz.label.ir_y", scene.lang))
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
        )
        scene.note(sample_text, y=1.08)
        scene.note(
            label(
                "viz.label.ir_note",
                scene.lang,
                n=data.n_with_base,
                left=label("viz.label.ir_left", scene.lang, n=data.n_without_base)
                if data.n_without_base
                else "",
            )
        )
        scene.default_title = label(
            "viz.label.ir_title",
            scene.lang,
            name=data.variable,
            base=calendar.labels(np.array([data.base_position]))[0],
        )
        return fig


__all__ = ["index_rebased"]
