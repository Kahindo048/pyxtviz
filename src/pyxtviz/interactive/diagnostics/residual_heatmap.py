"""``residual_heatmap``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.residual_heatmap`: the computation is the same
(``pyxtviz.data.residual_heatmap``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data.diagnostics.residual_heatmap import DEFAULT_THRESHOLD
from pyxtviz.data.diagnostics.residual_heatmap import residual_heatmap as compute
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.residual_heatmap import _NAMED_UP_TO
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("residual_heatmap")
def residual_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = False,
    standardize: bool = True,
    threshold: float = DEFAULT_THRESHOLD,
    sort: str = "size",
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a map of the residuals over the units and the periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals first (default ``False``).
    standardize
        Divide the residuals by their standard deviation (default ``True``).
    threshold
        Absolute size beyond which a residual is counted as large, above 0 (default 3).
    sort
        ``"size"`` (default: the unit with the largest absolute residual first) or ``"unit"`` (the
        order of the panel).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A diverging palette for the scale (default blue to vermilion); other kinds are ignored.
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
        If ``sort`` or ``threshold`` is invalid, the window holds no residual, or they are all the
        same.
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
            within=within,
            standardize=standardize,
            threshold=threshold,
            sort=sort,
            time=time,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        grid = np.asarray(data.grid, dtype=float)
        limit = max(data.threshold, float(np.nanpercentile(np.abs(grid), 99.5)))
        reduced = reduce_grid(grid, MAX_ROWS, MAX_COLUMNS, "mean")
        periods = [str(p) for p in calendar.labels(data.positions)]
        units = [str(u) for u in data.labels]
        columns = periods[:: reduced.column_block]
        rows = [
            units[i]
            if reduced.row_block == 1
            else f"{units[i]} … {units[min(i + reduced.row_block, len(units)) - 1]}"
            for i in range(0, len(units), reduced.row_block)
        ]
        scene.plot_background = theme.grid  # a cell without a residual
        fig.add_heatmap(
            z=reduced.values,
            x=columns,
            y=rows,
            zmin=-limit,
            zmax=limit,
            colorscale=scene.diverging_colorscale,
            hoverongaps=False,
            hovertemplate=f"%{{y}}<br>%{{x}}<br>{data.variable} = %{{z:.3g}}<extra></extra>",
            xgap=0,
            ygap=0,
            colorbar={
                "title": {
                    "text": label("viz.label.rhm_bar", scene.lang, name=data.variable)
                    if data.standardize
                    else data.variable,
                    "font": {"color": theme.muted},
                },
                "outlinewidth": 0,
                "thickness": 14,
            },
        )
        step = max(1, -(-len(columns) // 8))
        fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=columns[::step],
            showgrid=False,
            title_text=panel.time_name,
        )
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            showticklabels=data.n_units <= _NAMED_UP_TO,
            title_text=label(
                "viz.label.rhm_units_size" if sort == "size" else "viz.label.rhm_units",
                scene.lang,
            ),
        )
        notes = [
            label(
                "viz.label.rhm_note" if data.standardize else "viz.label.rhm_note_raw",
                scene.lang,
                n=data.n_large,
                cells=data.n_cells,
                threshold=data.threshold,
                units=data.n_units_large,
            )
        ]
        if reduced.row_block > 1:
            notes.append(label("viz.label.rhm_blocks", scene.lang, n=reduced.row_block))
        scene.note("; ".join(notes), y=-0.2)
        scene.default_title = label("viz.label.rhm_title", scene.lang, name=data.variable)
        return fig


__all__ = ["residual_heatmap"]
