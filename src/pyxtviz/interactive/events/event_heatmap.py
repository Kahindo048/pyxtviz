"""``event_heatmap``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.event_heatmap`: the computation is the same
(``pyxtviz.data.event_heatmap``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data.events.event_heatmap import event_heatmap as compute
from pyxtviz.data.events.event_window_lines import DEFAULT_WINDOW
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.events.event_heatmap import _NAMED_UP_TO
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("event_heatmap")
def event_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
    sort: str = "event",
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a map of a variable over the treated units and the periods from their event.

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
        such observation are left out, and the figure says so); the scale is then centred on 0.
    sort
        ``"event"`` (default: the earliest event first), ``"mean"`` (the highest mean first) or
        ``"unit"`` (the order of the panel).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A sequential palette for the scale (default ``viridis``), or a diverging one with
        ``rebase=True``; others are ignored.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` or ``window`` is invalid, the event is not defined (give exactly one of
        ``indicator`` and ``event_period``), or no treated unit is observed in the window.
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
            sort=sort,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        grid = np.asarray(data.grid, dtype=float)
        limit = float(np.nanmax(np.abs(grid))) if rebase else None
        reduced = reduce_grid(grid, MAX_ROWS, MAX_COLUMNS, "mean")
        units = [str(unit) for unit in data.labels]
        steps = [int(s) for s in data.steps[:: reduced.column_block]]
        rows = [
            units[i]
            if reduced.row_block == 1
            else f"{units[i]} … {units[min(i + reduced.row_block, len(units)) - 1]}"
            for i in range(0, len(units), reduced.row_block)
        ]
        scene.plot_background = theme.grid  # the cells that are not observed
        fig.add_heatmap(
            z=reduced.values,
            x=steps,
            y=rows,
            colorscale=scene.diverging_colorscale if rebase else scene.colorscale,
            zmin=-limit if limit is not None else None,
            zmax=limit,
            hoverongaps=False,
            hovertemplate=(f"%{{y}}<br>step %{{x}}<br>{data.variable} = %{{z:.4g}}<extra></extra>"),
            colorbar={
                "title": {
                    "text": label("viz.label.eh_bar_rebased", scene.lang, name=data.variable)
                    if rebase
                    else data.variable,
                    "font": {"color": theme.muted},
                },
                "outlinewidth": 0,
                "thickness": 14,
            },
        )
        first = int(data.steps[0])
        if first <= 0 <= int(data.steps[-1]):
            scene.vline(-0.5, theme.ink, dash="dot", width=1.2, above=True)
        fig.update_xaxes(
            showgrid=False, title_text=label("viz.label.eh_xlabel", scene.lang, event=data.event)
        )
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            showticklabels=data.n_units <= _NAMED_UP_TO,
            title_text=label(f"viz.label.eh_ylabel_{data.sort}", scene.lang),
        )
        notes = []
        if reduced.row_block > 1:
            notes.append(label("viz.label.eh_blocks", scene.lang, n=reduced.row_block))
        if data.n_dropped:
            notes.append(label("viz.label.eh_dropped", scene.lang, n=data.n_dropped))
        scene.note("; ".join(notes), y=-0.16)
        scene.default_title = label("viz.label.eh_title", scene.lang, name=data.variable)
        return fig


__all__ = ["event_heatmap"]
