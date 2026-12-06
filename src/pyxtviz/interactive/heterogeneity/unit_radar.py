"""``unit_radar``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.unit_radar`: the computation is the same
(``pyxtviz.data.unit_radar``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.unit_radar import unit_radar as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("unit_radar")
def unit_radar(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a radar chart of a few units over several variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Between 3 and 12 numeric variables; when omitted, the first numeric variables that change
        over time.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"`` (ranked by the first variable).
    sample
        Number of units to draw (default 4, at most 6).
    seed
        Seed of the random draw.
    highlight
        Labels of units to add to the units drawn (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per unit.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the units.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If fewer than 3 or more than 12 variables, more than 6 units, or a variable has the same
        mean in every unit.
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
            variables,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = len(data.names)
        side = max(theme.panel_height * 1.35, 3.6)
        scene.height_for_rows(round((side + 0.6) * PIXELS_PER_INCH), extra=0)
        spokes = [*data.names, data.names[0]]
        for i in range(data.labels.size):
            colour = scene.colors[i % len(scene.colors)]
            values = data.scaled[i]
            drawn = np.where(np.isfinite(values), values, 0.0)  # a missing spoke is drawn at 0
            ring = np.r_[drawn, drawn[:1]]
            raw = data.low + np.nan_to_num(values) * (data.high - data.low)
            fig.add_scatterpolar(
                r=ring,
                theta=spokes,
                mode="lines+markers",
                fill="toself",
                fillcolor=with_opacity(colour, 0.15),
                line={"color": colour, "width": 2.4},
                marker={"size": 5},
                name=str(data.labels[i]),
                customdata=np.r_[raw, raw[:1]],
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>%{theta}<br>mean %{customdata:.4g}"
                    "<br>scaled %{r:.2f}<extra></extra>"
                ),
            )
        axis = {
            "gridcolor": theme.grid,
            "linecolor": theme.muted,
            "tickcolor": theme.muted,
            "showgrid": True,
        }
        fig.update_layout(
            showlegend=legend is not False,
            polar={
                "bgcolor": theme.background,
                "radialaxis": {
                    **axis,
                    "range": [0, 1],
                    "tickmode": "array",
                    "tickvals": [0.25, 0.5, 0.75, 1.0],
                    "ticktext": ["", "", "", ""],
                    "showline": False,
                },
                "angularaxis": {
                    **axis,
                    "direction": "clockwise",
                    "rotation": 90,
                    "categoryarray": list(data.names),
                },
            },
        )
        scene.note(label("viz.label.radar_note", scene.lang), y=-0.04)
        scene.default_title = label("viz.label.radar_title", scene.lang, n=data.labels.size, k=k)
        return fig


__all__ = ["unit_radar"]
