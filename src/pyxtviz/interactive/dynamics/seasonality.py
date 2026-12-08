"""``seasonality``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.seasonality`: the computation is the same
(``pyxtviz.data.seasonality``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.seasonality import seasonality as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("seasonality")
def seasonality(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    season: int | None = None,
    within: bool = True,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the sub-series of a variable by phase of a cycle.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    season
        Periods in a cycle, from 2 to 12; inferred for a monthly (12) or quarterly (4) calendar and
        required otherwise.
    within
        Take the deviations from the unit mean first (default ``True``).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the sub-series.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the dashed lines.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``season`` is not from 2 to 12, cannot be inferred, or the window is shorter than a
        cycle.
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
        data = compute(panel, variable, season=season, within=within, time=time, lang=scene.lang)
        theme = scene.theme
        rows, columns = grid_shape(data.season, max_columns=4)
        fig = scene.subplots(
            rows,
            columns,
            shared_xaxes="all",
            shared_yaxes="all",
            subplot_titles=[str(name) for name in data.phase_names],
            horizontal_spacing=0.04,
            vertical_spacing=0.14 / max(rows, 1) * 2,
        )
        scene.height_for_rows(144, extra=110)
        x = np.arange(data.cycles.size)
        step = max(1, -(-x.size // 4))
        for phase in range(data.season):
            where: dict[str, Any] = {"row": phase // columns + 1, "col": phase % columns + 1}
            fig.add_scatter(
                x=x,
                y=data.mean[phase],
                mode="lines+markers",
                name=str(data.phase_names[phase]),
                customdata=[str(c) for c in data.cycles],
                line={"color": scene.colors[0], "width": 1.8},
                marker={"size": 5},
                hovertemplate="<b>%{fullData.name}</b><br>%{customdata}<br>%{y:.4g}<extra></extra>",
                showlegend=False,
                **where,
            )
            if np.isfinite(data.phase_mean[phase]):
                scene.hline(float(data.phase_mean[phase]), theme.ink, dash="dash", **where)
            scene.hline(
                0.0 if data.within else float(np.nanmean(data.phase_mean)),
                theme.grid,
                dash="solid",
                **where,
            )
        fig.update_xaxes(
            tickmode="array",
            tickvals=list(x[::step]),
            ticktext=[str(c) for c in data.cycles[::step]],
        )
        fig.update_xaxes(title_text=label("viz.label.seas_cycle", scene.lang), row=rows)
        fig.update_annotations(font={"size": 12, "color": theme.muted})
        scene.note(label("viz.label.seas_amplitude", scene.lang, amplitude=data.amplitude), y=-0.14)
        scene.default_title = label(
            "viz.label.seas_title_within" if data.within else "viz.label.seas_title",
            scene.lang,
            name=data.variable,
        )
        return fig


__all__ = ["seasonality"]
