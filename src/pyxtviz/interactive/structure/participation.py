"""``participation``, interactive: who is observed, and when (plotly).

The plotly version of :func:`pyxtviz.participation`: the same computation
(``pyxtviz.data.participation``), the same arguments (``width`` and ``height`` in pixels instead
of ``figsize``; there is no ``ax``).  What the screen adds: the unit and the period of a cell when
the pointer is over it, and zoom, so that a unit can be found among thousands.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.participation import participation as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("participation")
def participation(
    panel: ExtendedPanelLike,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a cell for each (unit, period) observed, with units grouped by participation pattern.

    Parameters
    ----------
    panel
        The declared panel.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the map has no legend.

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
        data = compute(panel, lang=scene.lang)
        periods = [str(p) for p in panel.calendar.labels(data.positions)]
        units = [str(unit) for unit in data.labels]
        colour = scene.colors[0]
        scene.plot_background = scene.theme.grid  # the cells that are not observed
        scene.fig.add_heatmap(
            z=np.where(data.present, 1.0, np.nan),
            x=periods,
            y=units,
            zmin=0,
            zmax=1,
            colorscale=[[0, colour], [1, colour]],
            showscale=False,
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<extra></extra>",
        )
        step = max(1, -(-len(periods) // 8))
        scene.fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=periods[::step],
            showgrid=False,
            title_text=panel.time_name,
        )
        scene.fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            showticklabels=False,
            title_text=label("viz.label.part_units", scene.lang),
        )
        scene.note(
            label(
                "viz.label.part_summary",
                scene.lang,
                patterns=data.n_patterns,
                share=100.0 * data.share_observed,
            )
        )
        return scene.fig


__all__ = ["participation"]
