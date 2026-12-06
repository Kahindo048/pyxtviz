"""``composition_stacked``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.composition_stacked`: the computation is the same
(``pyxtviz.data.composition_stacked``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.composition_stacked import composition_stacked as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("composition_stacked")
def composition_stacked(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    share: bool = False,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the sum of a variable in each group of a column as stacked areas.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    by
        Required: the column that defines the groups.
    share
        Divide each period by its total, so that the areas fill the height 0 to 1.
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
        ``False`` removes the key of the groups.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``by`` is not given, the variable has negative values, or its total is zero.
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
        data = compute(panel, variable, by=by, share=share, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        m = len(data.labels)
        colours = group_colors(m, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        names = group_names(data.labels, data.pooled, scene.lang)
        parts = np.nan_to_num(data.parts)
        for i in range(m):
            pattern = scene.pattern(i, with_opacity(colours[i], 0.9))
            fig.add_scatter(
                x=x,
                y=parts[i],
                name=names[i],
                mode="lines",
                stackgroup="one",
                line={"color": colours[i], "width": 0.6},
                fillcolor=with_opacity(colours[i], 0.9),
                **({"fillpattern": pattern} if pattern else {}),
                hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>",
            )
        fig.update_layout(showlegend=True, legend={"traceorder": "reversed"})
        fig.update_xaxes(range=[x[0], x[-1]], title_text=panel.time_name)
        fig.update_yaxes(
            range=[0, 1] if data.share else None,
            rangemode=None if data.share else "tozero",
            title_text=label(
                "viz.label.cs_share" if data.share else "viz.label.cs_total",
                scene.lang,
                name=data.variable,
            ),
        )
        scene.default_title = label(
            "viz.label.cs_title", scene.lang, name=data.variable, by=data.by
        )
        return fig


__all__ = ["composition_stacked"]
