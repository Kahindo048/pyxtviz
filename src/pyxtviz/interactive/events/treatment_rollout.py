"""``treatment_rollout``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.treatment_rollout`: the computation is the same
(``pyxtviz.data.treatment_rollout``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data.events.treatment_rollout import treatment_rollout as compute
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.events.treatment_rollout import _NAMED_UP_TO, _tint
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("treatment_rollout")
def treatment_rollout(
    panel: ExtendedPanelLike,
    indicator: str | None = None,
    *,
    sort: Literal["event", "unit"] = "event",
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the treatment of each unit in each period, the earliest event first.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of the 0/1 column that is non-zero when the unit is treated.  The event of a unit is
        the first period in which it is non-zero.
    sort
        ``"event"`` (default: the earliest event first, the units never treated last) or
        ``"unit"`` (the order of the panel).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the treated.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` to leave out the key of the three colours (default: shown).

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``indicator`` is missing, ``sort`` is not ``"event"`` or ``"unit"``, or no unit has an
        event.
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
        data = compute(panel, indicator, sort=sort, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        treated_colour = scene.colors[0]
        untreated_colour = _tint(treated_colour, theme.background)
        grid = np.asarray(data.grid, dtype=float)
        reduced = reduce_grid(grid, MAX_ROWS, MAX_COLUMNS, "max")
        block = reduced.row_block
        periods = [str(p) for p in calendar.labels(data.positions)]
        units = [str(unit) for unit in data.labels]
        columns = periods[:: reduced.column_block]
        rows = [i * block + (block - 1) / 2 for i in range(reduced.values.shape[0])]
        scene.plot_background = theme.grid  # a unit not seen in a period
        fig.add_heatmap(
            z=reduced.values,
            x=columns,
            y=rows,
            zmin=0.0,
            zmax=1.0,
            colorscale=[
                [0.0, untreated_colour],
                [0.5, untreated_colour],
                [0.5, treated_colour],
                [1.0, treated_colour],
            ],
            showscale=False,
            hoverongaps=False,
            text=[[units[min(int(r), len(units) - 1)]] * len(columns) for r in rows],
            hovertemplate="%{text}<br>%{x}<br>treated: %{z:.0f}<extra></extra>",
            xgap=0,
            ygap=0,
        )
        n = data.n_units
        shown = list(range(n)) if n <= _NAMED_UP_TO else []
        fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=periods[:: max(1, -(-len(periods) // 8))],
            showgrid=False,
            title_text=panel.time_name,
        )
        ordered = "viz.label.tr_units_event" if sort == "event" else "viz.label.tr_units"
        fig.update_yaxes(
            autorange="reversed",
            showgrid=False,
            tickmode="array",
            tickvals=shown,
            ticktext=[units[i] for i in shown],
            title_text=label(ordered, scene.lang),
        )
        if sort == "event" and 0 < data.n_treated < data.n_units:  # the units never treated
            scene.hline(data.n_treated - 0.5, theme.muted, dash="dot", width=1.0, above=True)
        if legend is not False:
            keys = [
                (label("viz.label.tr_treated", scene.lang), treated_colour, "rgba(0,0,0,0)"),
                (label("viz.label.tr_untreated", scene.lang), untreated_colour, theme.muted),
            ]
            if not np.isfinite(grid).all():
                keys.append((label("viz.label.tr_unseen", scene.lang), theme.grid, theme.muted))
            for name, colour, edge in keys:
                fig.add_scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    marker={
                        "color": colour,
                        "size": 12,
                        "symbol": "square",
                        "line": {"color": edge, "width": 1},
                    },
                    name=name,
                    hoverinfo="skip",
                )
            fig.update_layout(
                showlegend=True,
                legend={
                    "orientation": "h",
                    "x": 0.5,
                    "xanchor": "center",
                    "y": -0.16,
                    "yanchor": "top",
                },
            )
        if reduced.row_block > 1:
            scene.note(label("viz.label.tr_blocks", scene.lang, n=reduced.row_block), y=-0.24)
        key = "viz.label.tr_title" if data.n_treated else "viz.label.tr_title_none"
        scene.default_title = label(
            key,
            scene.lang,
            name=data.indicator,
            k=data.n_treated,
            n=data.n_units,
            m=data.cohorts.size,
        )
        return fig


__all__ = ["treatment_rollout"]
