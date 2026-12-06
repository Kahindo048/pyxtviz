"""``variation_scatter``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.variation_scatter`: the computation is the same
(``pyxtviz.data.variation_scatter``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.variation_scatter import variation_scatter as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.distribution.variation_scatter import _NAME_LIMIT, _label_slots
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("variation_scatter")
def variation_scatter(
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
    """Draw each variable by its within share of the variance and its share of changing units.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first 40 numeric variables of
        the panel (with a warning if there are more).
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
        ``False`` removes the key of the colours.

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
        scene.height_for_rows(round(1.1 * theme.panel_height * PIXELS_PER_INCH), extra=0)
        colour_of = {
            "varying": scene.colors[0],
            "common": scene.colors[1 % len(scene.colors)],
            "time_invariant": theme.grey,
            "constant": theme.grey,
        }
        x = 100.0 * np.nan_to_num(data.within_share, nan=0.0)
        y = 100.0 * np.nan_to_num(data.units_varying_share, nan=0.0)
        slots = _label_slots(x, y) if len(data.names) <= _NAME_LIMIT else {}
        groups = (  # (the kinds that have the colour, the text of the key)
            (("varying",), "viz.label.vs_varying"),
            (("common",), "viz.label.vs_common"),
            (("time_invariant", "constant"), "viz.label.vs_absorbed"),
        )
        for kinds, key in groups:
            rows = [i for i, kind in enumerate(data.kinds) if kind in kinds]
            if not rows:
                continue
            fig.add_scatter(
                x=x[rows],
                y=y[rows],
                mode="markers+text" if slots else "markers",
                text=[data.names[i] for i in rows],
                textposition=[
                    "top right" if slots.get(i, 0) == 0 else "bottom right" for i in rows
                ],
                textfont={"color": theme.muted, "size": 11},
                customdata=[data.kinds[i] for i in rows],
                marker={
                    "color": colour_of[kinds[0]],
                    "size": 10,
                    "line": {"color": theme.background, "width": 1},
                },
                name=label(key, scene.lang),
                hovertemplate="<b>%{text}</b><br>%{x:.1f} % within<br>%{y:.1f} % of the units"
                "<extra></extra>",
                showlegend=True,
            )
        fig.update_layout(
            showlegend=True,
            legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.25},
        )
        fig.update_xaxes(range=[-4, 104], title_text=label("viz.label.vs_x", scene.lang))
        fig.update_yaxes(range=[-5, 108], title_text=label("viz.label.vs_y", scene.lang))
        n_varying = sum(kind == "varying" for kind in data.kinds)
        scene.default_title = label(
            "viz.label.vs_title", scene.lang, n=n_varying, k=len(data.names)
        )
        return fig


__all__ = ["variation_scatter"]
