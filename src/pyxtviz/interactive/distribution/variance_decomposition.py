"""``variance_decomposition``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.variance_decomposition`: the computation is the same
(``pyxtviz.data.variance_decomposition``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.variance_decomposition import variance_decomposition as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    ink_on,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("variance_decomposition")
def variance_decomposition(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw, for each variable, the between and within shares of its variation.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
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
        ``False`` removes the key of the two parts.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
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
        data = compute(panel, variables, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        k = len(data.names)
        scene.height_for_rows(
            round(max(0.55 * theme.panel_height, 1.5 + 0.38 * k) * PIXELS_PER_INCH), extra=0
        )
        between_colour, within_colour = (scene.colors[i % len(scene.colors)] for i in range(2))
        between = 100.0 * np.nan_to_num(data.between_share, nan=0.0)
        within = 100.0 * np.nan_to_num(data.within_share, nan=0.0)
        names = list(data.names)
        for share, colour, key in (
            (between, between_colour, "viz.label.vd_between"),
            (within, within_colour, "viz.label.vd_within"),
        ):
            fig.add_bar(
                y=names,
                x=share,
                orientation="h",
                width=0.62,
                name=label(key, scene.lang),
                marker={"color": colour},
                text=[
                    label("viz.label.vd_percent", scene.lang, pct=value) if value >= 9.0 else ""
                    for value in share
                ],
                textposition="inside",
                insidetextanchor="middle",
                textfont={"color": ink_on(colour), "size": 11},
                hovertemplate="%{y}<br>%{fullData.name}: %{x:.1f} %<extra></extra>",
            )
        fig.update_layout(
            barmode="stack",
            showlegend=True,
            legend={
                "orientation": "h",
                "x": 0.5,
                "xanchor": "center",
                "y": -0.25 if k > 1 else -0.5,
            },
        )
        fig.update_xaxes(range=[0, 100], title_text=label("viz.label.vd_share", scene.lang))
        fig.update_yaxes(autorange="reversed", showgrid=False)
        scene.default_title = label("viz.label.vd_title", scene.lang, k=k)
        return fig


__all__ = ["variance_decomposition"]
