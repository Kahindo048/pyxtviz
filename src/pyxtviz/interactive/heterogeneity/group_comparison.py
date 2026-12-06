"""``group_comparison``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.group_comparison`: the computation is the same
(``pyxtviz.data.group_comparison``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.group_comparison import group_comparison as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("group_comparison")
def group_comparison(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the median path and the distribution of a variable in each group of ``by``.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    by
        Required: the column (or index level) that defines the groups, of any type.  A column that
        changes within a unit (a treatment) groups the observations.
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
        Accepted for uniformity; the groups are named on the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``by`` is not given, or another option is invalid.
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
        data = compute(panel, variable, by=by, time=time, lang=scene.lang)
        calendar, theme = panel.calendar, scene.theme
        fig = scene.subplots(
            1,
            2,
            shared_yaxes=True,
            column_widths=[2.4, 1.0],
            horizontal_spacing=0.04,
            subplot_titles=[
                label("viz.label.gc_over_time", scene.lang),
                label("viz.label.gc_distribution", scene.lang),
            ],
        )
        m = data.n_groups
        colours = group_colors(m, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        names = [
            label("viz.label.gc_other", scene.lang, n=data.pooled) if name is None else str(name)
            for name in data.labels
        ]
        for g in range(m):
            x = time_values(calendar, data.positions[g])
            scene.band(x, data.q1[g], data.q3[g], colours[g], opacity=0.13, row=1, col=1)
            fig.add_scatter(
                x=x,
                y=data.median[g],
                mode="lines",
                name=names[g],
                line={"color": colours[g], "width": 2},
                hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>median %{y:.4g}<extra></extra>",
                showlegend=False,
                row=1,
                col=1,
            )
            scene.end_label(x, data.median[g], names[g], colours[g])
        for g in range(m):
            low = data.whisker_low[g] if np.isfinite(data.whisker_low[g]) else data.box_q1[g]
            high = data.whisker_high[g] if np.isfinite(data.whisker_high[g]) else data.box_q3[g]
            fig.add_box(
                x=[names[g]],
                q1=[data.box_q1[g]],
                median=[data.box_median[g]],
                q3=[data.box_q3[g]],
                lowerfence=[low],
                upperfence=[high],
                name=names[g],
                fillcolor=with_opacity(colours[g], 0.6),
                line={"color": colours[g], "width": 1.5},
                width=0.6,
                showlegend=False,
                row=1,
                col=2,
            )
        if data.outlier_group.size:
            fig.add_scatter(
                x=[names[int(g)] for g in data.outlier_group],
                y=data.outlier_value,
                mode="markers",
                marker={"color": theme.muted, "size": 4},
                hovertemplate="%{x}<br>%{y:.4g}<extra></extra>",
                showlegend=False,
                row=1,
                col=2,
            )
        fig.update_xaxes(title_text=panel.time_name, row=1, col=1)
        fig.update_yaxes(title_text=data.variable, row=1, col=1)
        fig.update_xaxes(
            type="category",
            range=[-0.6, m - 0.4],
            showgrid=False,
            tickangle=30 if m > 4 else 0,
            row=1,
            col=2,
        )
        scene.default_title = label(
            "viz.label.gc_title", scene.lang, name=data.variable, by=data.by
        )
        return fig


__all__ = ["group_comparison"]
