"""``bump_rank``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.bump_rank`: the computation is the same
(``pyxtviz.data.bump_rank``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.bump_rank import DEFAULT_UNITS
from pyxtviz.data.dynamics.bump_rank import bump_rank as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("bump_rank")
def bump_rank(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = DEFAULT_UNITS,
    ascending: bool = False,
    follow: Sequence[Any] | None = None,
    bold: Sequence[Any] = (),
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the rank of some units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units followed, from 2 to 30 (default 8): the ones with the best average rank.
    ascending
        Rank the lowest value first (default: the highest).
    follow
        A list of unit labels to follow instead of the best ``n``.
    bold
        Labels of units to draw thicker (at most three; they are followed even if not best).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per unit, in order.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the units are named at the end of their line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``n`` is not from 2 to 30 or fewer than two units can be ranked.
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
            n=n,
            ascending=ascending,
            follow=follow,
            bold=bold,
            time=time,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        k = data.labels.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.6 + 0.3 * k) * PIXELS_PER_INCH), extra=0
        )
        x = time_values(calendar, data.positions)
        colours = group_colors(k, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        thick = set(data.highlight.tolist())
        for row in thick:
            if colours[row] == theme.grey:
                colours = (*colours[:row], theme.ink, *colours[row + 1 :])
        for row in range(k):
            fig.add_scatter(
                x=x,
                y=data.rank[row],
                mode="lines+markers",
                name=str(data.labels[row]),
                line={"color": colours[row], "width": 3.0 if row in thick else 1.6},
                marker={"size": 7 if row in thick else 5},
                hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>rank %{y:d}<extra></extra>",
                showlegend=False,
            )
            scene.end_label(x, data.rank[row], str(data.labels[row]), colours[row])
        fig.update_yaxes(
            autorange=False,
            range=[float(np.nanmax(data.rank)) + 0.7, 0.3],  # rank 1 on top
            dtick=1,
            title_text=label("viz.label.br_y", scene.lang),
        )
        fig.update_xaxes(title_text=panel.time_name)
        scene.note(
            label(
                "viz.label.br_note",
                scene.lang,
                shown=k,
                first=label(
                    "viz.label.br_lowest" if data.ascending else "viz.label.br_highest",
                    scene.lang,
                ),
                max=int(np.max(data.n_ranked)),
            )
        )
        scene.default_title = label("viz.label.br_title", scene.lang, name=data.variable)
        return fig


__all__ = ["bump_rank"]
