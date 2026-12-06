"""``rank_stability``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.rank_stability`: the computation is the same
(``pyxtviz.data.rank_stability``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.rank_stability import rank_stability as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("rank_stability")
def rank_stability(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the rank correlation of the units between every two periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette (a diverging one centres on 0, e.g. ``"blue_vermilion"``), the colours of
        the correlations.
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
        If fewer than 2 periods have enough units.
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
        data = compute(panel, variable, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        k = data.positions.size
        side = max(theme.panel_height, 2.0 + 0.28 * k)
        scene.height_for_rows(round((side + 0.5) * PIXELS_PER_INCH), extra=0)
        names = [str(p) for p in calendar.labels(data.positions)]
        cells = [
            [
                f"{data.rho[a, b]:.2f}"
                if k <= 12 and abs(a - b) <= 1 and np.isfinite(data.rho[a, b])
                else ""
                for b in range(k)
            ]
            for a in range(k)
        ]
        fig.add_heatmap(
            z=data.rho,
            x=names,
            y=names,
            zmin=-1.0,
            zmax=1.0,
            colorscale=scene.diverging_colorscale,
            text=cells,
            texttemplate="%{text}",
            textfont={"size": 11, "color": theme.ink},
            hoverongaps=False,
            hovertemplate="%{y} × %{x}<br>rho = %{z:.3f}<extra></extra>",
            xgap=0,
            ygap=0,
            colorbar={
                "title": {
                    "text": label("viz.label.rs_bar", scene.lang),
                    "font": {"color": theme.muted},
                },
                "outlinewidth": 0,
                "thickness": 14,
                "len": 0.8,
            },
        )
        scene.plot_background = theme.grid
        fig.update_xaxes(type="category", showgrid=False, tickangle=-90, constrain="domain")
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            scaleanchor="x",
            constrain="domain",
        )
        scene.note(
            label(
                "viz.label.rs_note",
                scene.lang,
                mean=data.mean_consecutive,
                shown=k,
                n=data.n_periods,
            ),
            y=-0.2 if k > 8 else -0.12,
        )
        scene.default_title = label("viz.label.rs_title", scene.lang, name=data.variable)
        return fig


__all__ = ["rank_stability"]
