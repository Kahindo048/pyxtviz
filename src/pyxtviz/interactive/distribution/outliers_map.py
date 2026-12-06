"""``outliers_map``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.outliers_map`: the computation is the same
(``pyxtviz.data.outliers_map``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.outliers_map import outliers_map as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("outliers_map")
def outliers_map(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    threshold: float = 3.5,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the observations that are far from the median of their unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column; when omitted, the first numeric variable that changes over time.
    threshold
        Absolute modified z-score above which an observation is flagged (default 3.5, the usual
        choice).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
        The scores are computed on the whole history of each unit.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the low
        and the high observations.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the colours.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``threshold`` is not a positive number.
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
        data = compute(panel, variable, threshold=threshold, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        k = data.labels.size
        scene.default_title = label("viz.label.om_title", scene.lang, name=data.variable)
        if k == 0:
            fig.update_xaxes(visible=False)
            fig.update_yaxes(visible=False)
            fig.add_annotation(
                text=label(
                    "viz.label.om_none", scene.lang, name=data.variable, threshold=data.threshold
                ),
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font={"color": theme.muted, "size": 13},
            )
            return fig
        scene.height_for_rows(
            round(max(0.8 * theme.panel_height, 1.9 + 0.2 * k) * PIXELS_PER_INCH), extra=0
        )
        low, high = scene.colors[0], scene.colors[1 % len(scene.colors)]
        classes = np.where(
            np.isnan(data.score), np.nan, np.where(data.flagged, np.sign(data.score), 0.0)
        )
        periods = [str(p) for p in calendar.labels(data.positions)]
        rows = [
            label("viz.label.om_row", scene.lang, unit=unit, n=int(n))
            for unit, n in zip(data.labels, data.n_flagged, strict=True)
        ]
        scene.plot_background = theme.background  # a period without a score
        fig.add_heatmap(
            z=classes,
            x=periods,
            y=rows,
            zmin=-1.5,
            zmax=1.5,
            colorscale=[
                [0, low],
                [1 / 3, low],
                [1 / 3, theme.grid],
                [2 / 3, theme.grid],
                [2 / 3, high],
                [1, high],
            ],
            showscale=False,
            customdata=data.score,
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<br>score %{customdata:.2f}<extra></extra>",
        )
        for colour, key in (
            (high, "viz.label.om_high"),
            (low, "viz.label.om_low"),
            (theme.grid, "viz.label.om_usual"),
        ):
            fig.add_scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker={
                    "symbol": "square",
                    "size": 11,
                    "color": colour,
                    "line": {"color": theme.muted, "width": 1},
                },
                name=label(key, scene.lang),
                showlegend=True,
            )
        fig.update_layout(
            showlegend=True,
            legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.18},
        )
        step = max(1, -(-len(periods) // 8))
        fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=periods[::step],
            showgrid=False,
            title_text=panel.time_name,
        )
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            tickfont={"size": 9 if k > 24 else 12},
            title_text=label("viz.label.om_units", scene.lang),
        )
        scene.default_title += "\n" + label(
            "viz.label.om_note",
            scene.lang,
            flagged=data.n_flagged_total,
            scored=data.n_scored,
            units=data.n_units_flagged,
            n=data.n_units,
        )
        return fig


__all__ = ["outliers_map"]
