"""``missing_heatmap``, interactive: the share of missing values, by period or by unit (plotly).

The plotly version of :func:`pyxtviz.missing_heatmap`: the same computation
(``pyxtviz.data.missing_heatmap``), the same arguments (``width`` and ``height`` in pixels instead
of ``figsize``; there is no ``ax``).  What the screen adds: the variable, the period or unit and
the share of missing values of a cell when the pointer is over it, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data.structure.missing_heatmap import missing_heatmap as compute
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go

#: With more units than this, their names are not written under the map.
_UNITS_NAMED_UP_TO = 40


@register_interactive("missing_heatmap")
def missing_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    over: Literal["period", "unit"] = "period",
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the share of missing values of each variable, by period or by unit.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).  A column that is not numeric cannot be examined.
    over
        ``"period"`` (default): a column per period; ``"unit"``: a column per unit, the most
        incomplete first.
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
        Accepted for uniformity; the colour bar is the key of the map.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``over`` is not ``"period"`` or ``"unit"``.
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
        data = compute(panel, variables, over=over, time=time, lang=scene.lang)
        k = len(data.names)
        scene.height_for_rows(
            round(max(0.6 * scene.theme.panel_height, 1.5 + 0.28 * k) * PIXELS_PER_INCH), extra=0
        )
        reduced = reduce_grid(np.asarray(data.share, dtype=float), MAX_ROWS, MAX_COLUMNS, "mean")
        if data.over == "period":
            assert data.positions is not None
            columns = [str(p) for p in panel.calendar.labels(data.positions)]
        else:
            assert data.labels is not None
            columns = [str(unit) for unit in data.labels]
        columns = columns[:: reduced.column_block]
        rows = [
            label("viz.label.mh_row", scene.lang, name=name, pct=pct)
            for name, pct in zip(data.names, data.pct_missing, strict=True)
        ]
        colour = scene.colors[0]
        scene.plot_background = scene.theme.grid  # a period with no observation at all
        scene.fig.add_heatmap(
            z=reduced.values * 100.0,
            x=columns,
            y=rows,
            zmin=0,
            zmax=100,
            colorscale=[[0, scene.theme.background], [1, colour]],
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<br>%{z:.1f} %<extra></extra>",
            colorbar={
                "title": {
                    "text": label("viz.label.mh_colorbar", scene.lang),
                    "font": {"color": scene.theme.muted},
                },
                "tickvals": [0, 50, 100],
                "outlinewidth": 0,
                "thickness": 14,
            },
        )
        scene.fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            tickfont={"size": 9 if k > 15 else 12},
        )
        n = data.n_columns
        if data.over == "period":
            step = max(1, -(-len(columns) // 8))
            scene.fig.update_xaxes(
                type="category",
                tickmode="array",
                tickvals=columns[::step],
                showgrid=False,
                title_text=panel.time_name,
            )
        else:
            scene.fig.update_xaxes(
                type="category",
                showgrid=False,
                showticklabels=n <= _UNITS_NAMED_UP_TO,
                tickangle=-90,
                title_text=label("viz.label.mh_units", scene.lang),
            )
        if reduced.column_block > 1:
            what = (
                "viz.label.mh_what_periods" if data.over == "period" else "viz.label.mh_what_units"
            )
            scene.note(
                label(
                    "viz.label.mh_blocks",
                    scene.lang,
                    n=reduced.column_block,
                    what=label(what, scene.lang),
                )
            )
        overall = float(np.mean(data.pct_missing))
        scene.default_title = (
            label("viz.label.mh_title", scene.lang, pct=overall, k=k)
            if data.any_missing
            else label("viz.label.mh_none", scene.lang, k=k)
        )
        return scene.fig


__all__ = ["missing_heatmap"]
