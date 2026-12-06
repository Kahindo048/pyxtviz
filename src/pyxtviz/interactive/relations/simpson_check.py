"""``simpson_check``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.simpson_check`: the computation is the same
(``pyxtviz.data.simpson_check``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import sqrt
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.simpson_check import simpson_check as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.points import point_style
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("simpson_check")
def simpson_check(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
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
    """Draw the points and lines of some units and the pooled, between and within slopes.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    units
        ``None`` for a sample, or a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``: the units whose points are drawn (the slopes use every unit).
    sample
        Number of units to draw (default 12).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in the second colour and above (at most three).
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
        Accepted for uniformity; the panels are named above them.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, or too few rows can be used.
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
            cast("str", x),
            cast("str", y),
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme = scene.theme
        fig = scene.subplots(
            1,
            2,
            column_widths=[1.7, 1.0],
            horizontal_spacing=0.1,
            subplot_titles=[
                label("viz.label.sc_left", scene.lang),
                label("viz.label.sc_right", scene.lang),
            ],
        )
        k = len(data.points_x)
        colours = group_colors(k, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        low = min(float(np.min(v)) for v in data.points_x)
        high = max(float(np.max(v)) for v in data.points_x)
        ends = np.array([low, high])
        names = [str(u) for u in data.selection.labels]
        hover = (
            f"<b>%{{text}}</b><br>{data.x_name} %{{x:.4g}}<br>{data.y_name} %{{y:.4g}}"
            "<extra></extra>"
        )
        for i in range(k):
            style = point_style(data.points_x[i].size)
            fig.add_scatter(
                x=data.points_x[i],
                y=data.points_y[i],
                text=[names[i]] * data.points_x[i].size,
                mode="markers",
                marker={
                    "color": colours[i],
                    "size": round(sqrt(style.size) * PIXELS_PER_INCH / 72, 1),
                    "opacity": 0.7,
                    "line": {"width": 0},
                },
                hovertemplate=hover,
                showlegend=False,
                row=1,
                col=1,
            )
            if np.isfinite(data.unit_slope[i]):
                fig.add_scatter(
                    x=ends,
                    y=data.unit_intercept[i] + data.unit_slope[i] * ends,
                    mode="lines",
                    line={"color": colours[i], "width": 1.2},
                    hoverinfo="skip",
                    showlegend=False,
                    row=1,
                    col=1,
                )
        if np.isfinite(data.pooled.slope):
            fig.add_scatter(
                x=ends,
                y=data.pooled.intercept + data.pooled.slope * ends,
                mode="lines",
                line={"color": theme.ink, "width": 2.5, "dash": "dash"},
                hoverinfo="skip",
                showlegend=False,
                row=1,
                col=1,
            )
        fig.update_xaxes(title_text=data.x_name, row=1, col=1)
        fig.update_yaxes(title_text=data.y_name, row=1, col=1)
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=-0.22,
        )
        rows = np.arange(3)
        parts = ("pooled", "between", "within")
        estimates = (data.pooled, data.between, data.within)
        scene.vline(0.0, theme.ink, width=0.8, row=1, col=2)
        for row, part, estimate in zip(rows, parts, estimates, strict=True):
            if not np.isfinite(estimate.slope):
                continue
            lo, hi = estimate.interval()
            fig.add_scatter(
                x=[estimate.slope],
                y=[int(row)],
                mode="markers",
                marker={
                    "color": scene.colors[0],
                    "size": 9,
                    "line": {"color": theme.background, "width": 1},
                },
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": [hi - estimate.slope],
                    "arrayminus": [estimate.slope - lo],
                    "color": scene.colors[0],
                    "thickness": 2,
                    "width": 0,
                },
                hovertemplate=(
                    f"{label(f'viz.label.sc_{part}', scene.lang)}<br>slope %{{x:.4g}}"
                    f"<br>[{lo:.4g}, {hi:.4g}]<extra></extra>"
                ),
                showlegend=False,
                row=1,
                col=2,
            )
        fig.update_yaxes(
            tickmode="array",
            tickvals=list(rows),
            ticktext=[label(f"viz.label.sc_{part}", scene.lang) for part in parts],
            range=[2.6, -0.6],
            showgrid=False,
            row=1,
            col=2,
        )
        fig.update_xaxes(title_text=label("viz.label.sc_slope", scene.lang), row=1, col=2)
        scene.default_title = label(
            "viz.label.sc_title",
            scene.lang,
            y=data.y_name,
            x=data.x_name,
            verdict=label(f"viz.label.sc_{data.verdict}", scene.lang),
        )
        return fig


__all__ = ["simpson_check"]
