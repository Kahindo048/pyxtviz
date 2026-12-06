"""``bubble_periods``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.bubble_periods`: the computation is the same
(``pyxtviz.data.bubble_periods``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.bubble_periods import MAX_PERIODS
from pyxtviz.data.relations.bubble_periods import bubble_periods as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.relations.bubble_periods import _AREA
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("bubble_periods")
def bubble_periods(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    size: str | None = None,
    color: str | None = None,
    n_periods: int = MAX_PERIODS,
    sample_seed: int = 0,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the cloud of ``x`` and ``y`` in a few periods, with a size and a colour.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    size
        Optional variable whose value sets the area of each bubble.
    color
        Optional variable whose value sets the colour of each bubble (a continuous scale: the
        palette asked for, ``"viridis"`` by default).
    n_periods
        Periods drawn, from 2 to 6 (default 6), evenly spread.
    sample_seed
        Seed of the sample of units of a period that has more than 400.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the first colour of a categorical one
        is the bubbles when no colour variable is given.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar and the note are the key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``n_periods`` is not from 2 to 6, or no period has enough
        units.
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
            size=size,
            color=color,
            n_periods=n_periods,
            sample_seed=sample_seed,
            time=time,
            lang=scene.lang,
        )
        calendar, theme = panel.calendar, scene.theme
        m = data.positions.size
        rows, columns = grid_shape(m, max_columns=3)
        fig = scene.subplots(
            rows,
            columns,
            shared_xaxes="all",
            shared_yaxes="all",
            subplot_titles=[
                label(
                    "viz.label.bp_panel",
                    scene.lang,
                    period=calendar.labels(data.positions[i : i + 1])[0],
                    n=int(data.n_units[i]),
                )
                for i in range(m)
            ],
            horizontal_spacing=0.05,
            vertical_spacing=0.14 / max(rows, 1) * 2,
        )
        scene.height_for_rows(round(2.0 * PIXELS_PER_INCH), extra=round(0.6 * PIXELS_PER_INCH))
        x0, x1, y0, y1 = data.limits
        pad_x, pad_y = 0.05 * (x1 - x0 or 1.0), 0.05 * (y1 - y0 or 1.0)
        colors = data.color
        has_color = colors is not None
        for i in range(m):
            if data.size is not None and data.size_range is not None:
                low, high = data.size_range
                span = (high - low) or 1.0
                area = _AREA[0] + (_AREA[1] - _AREA[0]) * (data.size[i] - low) / span
            else:
                area = np.full(np.shape(data.x[i]), 24.0)
            marker: dict[str, Any] = {
                "size": np.sqrt(area) * PIXELS_PER_INCH / 72,
                "sizemode": "diameter",
                "opacity": 0.75 if has_color else 0.7,
                "line": {"color": theme.background, "width": 0.4},
            }
            if colors is not None:
                marker.update(color=colors[i], coloraxis="coloraxis")
            else:
                marker["color"] = scene.colors[0]
            fig.add_scatter(
                x=data.x[i],
                y=data.y[i],
                mode="markers",
                marker=marker,
                customdata=np.column_stack(
                    [
                        data.size[i] if data.size is not None else np.zeros(np.shape(data.x[i])),
                        colors[i] if colors is not None else np.zeros(np.shape(data.x[i])),
                    ]
                ),
                hovertemplate=f"{data.x_name} = %{{x:.4g}}<br>{data.y_name} = %{{y:.4g}}"
                + (f"<br>{data.size_name} = %{{customdata[0]:.4g}}" if data.size_name else "")
                + (f"<br>{data.color_name} = %{{customdata[1]:.4g}}" if data.color_name else "")
                + "<extra></extra>",
                showlegend=False,
                row=i // columns + 1,
                col=i % columns + 1,
            )
        fig.update_xaxes(range=[x0 - pad_x, x1 + pad_x])
        fig.update_yaxes(range=[y0 - pad_y, y1 + pad_y])
        fig.update_xaxes(title_text=data.x_name, row=rows)
        fig.update_yaxes(title_text=data.y_name, col=1)
        fig.update_annotations(font={"size": 12, "color": theme.muted})
        if has_color:
            cmin, cmax = data.color_range if data.color_range is not None else (None, None)
            fig.update_layout(
                coloraxis={
                    "colorscale": scene.colorscale,
                    "cmin": cmin,
                    "cmax": cmax,
                    "colorbar": {
                        "title": {"text": data.color_name or "", "font": {"color": theme.muted}},
                        "outlinewidth": 0,
                        "thickness": 14,
                    },
                }
            )
        scene.default_title = label("viz.label.bp_title", scene.lang, y=data.y_name, x=data.x_name)
        if data.size_name is not None and data.size_range is not None:
            scene.default_title += "\n" + label(
                "viz.label.bp_size",
                scene.lang,
                name=data.size_name,
                low=data.size_range[0],
                high=data.size_range[1],
            )
        return fig


__all__ = ["bubble_periods"]
