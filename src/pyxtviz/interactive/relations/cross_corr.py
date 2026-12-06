"""``cross_corr``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.cross_corr`: the computation is the same
(``pyxtviz.data.cross_corr``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.cross_corr import cross_corr as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("cross_corr")
def cross_corr(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    max_lag: int = 4,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the correlation of ``x`` with ``y`` at each lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
    max_lag
        Largest lag, from 1 to 20 (default 4); the lags run from ``-max_lag`` to ``max_lag``.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the overall
        and the within bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the two kinds of bars.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``max_lag`` is not from 1 to 20, or no pair can be formed.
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
            panel, cast("str", x), cast("str", y), max_lag=max_lag, time=time, lang=scene.lang
        )
        theme, fig = scene.theme, scene.fig
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        lags = data.lags.astype(float)
        scene.band(lags, -data.band, data.band, theme.grey, opacity=0.35)
        scene.hline(0.0, theme.ink, dash="solid", width=0.8)
        for values, colour, key in (
            (data.overall, first, "viz.label.cc_overall"),
            (data.within, second, "viz.label.cc_within"),
        ):
            fig.add_bar(
                x=lags,
                y=np.nan_to_num(values),
                name=label(key, scene.lang),
                marker={"color": colour},
                customdata=values,
                hovertemplate="lag %{x:.0f}<br>%{customdata:.3f}<extra>%{fullData.name}</extra>",
            )
        fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05, showlegend=True)
        fig.update_layout(legend={"x": 1, "xanchor": "right", "y": 1, "yanchor": "top"})
        fig.update_xaxes(
            tickmode="array",
            tickvals=lags,
            title_text=label("viz.label.cc_x", scene.lang, x=data.x_name, y=data.y_name),
        )
        fig.update_yaxes(range=[-1.05, 1.05], title_text=label("viz.label.cc_y", scene.lang))
        scene.note(label("viz.label.cc_note", scene.lang))
        scene.default_title = label("viz.label.cc_title", scene.lang, x=data.x_name, y=data.y_name)
        return fig


__all__ = ["cross_corr"]
