"""``heatmap_unit_time``, interactive: a map of a variable over the units and the periods (plotly).

The plotly version of :func:`pyxtviz.heatmap_unit_time`: the same computation
(``pyxtviz.data.heatmap_unit_time``), the same arguments (``width`` and ``height`` in pixels
instead of ``figsize``; there is no ``ax``).  What the screen adds: the unit, the period and the
value of a cell when the pointer is over it, and zoom.  A grid larger than a screen shows is
summarised in blocks, as in the matplotlib figure, and the figure says so.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data.dynamics.heatmap_unit_time import heatmap_unit_time as compute
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.dynamics.heatmap_unit_time import _NAMED_UP_TO
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("heatmap_unit_time")
def heatmap_unit_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    sort: Literal["mean", "unit"] = "mean",
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a map of a variable over the units and the periods, with the value under the pointer.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"mean"`` (default: the unit with the highest mean first) or ``"unit"`` (the order of the
        panel).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A sequential palette for the scale (default ``viridis``); a categorical one is ignored.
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
        If ``sort`` is not ``"mean"`` or ``"unit"``.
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
        data = compute(panel, variable, time=time, sort=sort, lang=scene.lang)
        reduced = reduce_grid(np.asarray(data.grid, dtype=float), MAX_ROWS, MAX_COLUMNS, "mean")
        periods = [str(p) for p in panel.calendar.labels(data.positions)]
        units = [str(unit) for unit in data.labels]
        columns = periods[:: reduced.column_block]
        rows = [
            units[i]
            if reduced.row_block == 1
            else f"{units[i]} … {units[min(i + reduced.row_block, len(units)) - 1]}"
            for i in range(0, len(units), reduced.row_block)
        ]
        scene.plot_background = scene.theme.grid  # the cells that are not observed
        scene.fig.add_heatmap(
            z=reduced.values,
            x=columns,
            y=rows,
            colorscale=scene.colorscale,
            hoverongaps=False,
            hovertemplate=f"%{{y}}<br>%{{x}}<br>{data.variable} = %{{z:.4g}}<extra></extra>",
            colorbar={
                "title": {"text": data.variable, "font": {"color": scene.theme.muted}},
                "outlinewidth": 0,
                "thickness": 14,
            },
        )
        step = max(1, -(-len(columns) // 8))
        scene.fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=columns[::step],
            showgrid=False,
            title_text=panel.time_name,
        )
        ordered = "viz.label.hut_units_mean" if sort == "mean" else "viz.label.hut_units"
        scene.fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            showticklabels=data.n_units <= _NAMED_UP_TO,
            title_text=label(ordered, scene.lang),
        )
        if reduced.row_block > 1:
            scene.note(label("viz.label.hut_blocks", scene.lang, n=reduced.row_block))
        scene.default_title = label("viz.label.hut_title", scene.lang, name=data.variable)
        return scene.fig


__all__ = ["heatmap_unit_time"]
