"""``hexbin_big``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.hexbin_big`: the computation is the same
(``pyxtviz.data.hexbin_big``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.hexbin_big import GRIDSIZE
from pyxtviz.data.relations.hexbin_big import hexbin_big as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.relations.hexbin_big import _LOG_FROM
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("hexbin_big")
def hexbin_big(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    gridsize: int = GRIDSIZE,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the points of ``y`` against ``x`` counted in hexagons.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    gridsize
        Hexagons across the horizontal extent, from 5 to 500 (default 40).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette (a continuous one: ``"viridis"``, ``"cividis"``), the colours of the
        counts.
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
        If ``x`` or ``y`` is not given, or ``gridsize`` is not from 5 to 500.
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
            panel, cast("str", x), cast("str", y), gridsize=gridsize, time=time, lang=scene.lang
        )
        from plotly.colors import sample_colorscale

        fig = scene.fig
        w, h = data.width, data.step
        top, bottom = int(np.max(data.count)), int(np.min(data.count))
        use_log = top >= _LOG_FROM * bottom
        counts = data.count.astype(float)
        value = np.log10(counts) if use_log else counts
        low, high = (np.log10(bottom), np.log10(top)) if use_log else (0.0, float(top))
        span = (high - low) or 1.0
        corners = np.array(
            [[0.5, -0.5], [0.5, 0.5], [0.0, 1.0], [-0.5, 0.5], [-0.5, -0.5], [0.0, -1.0]]
        ) * [w, h / 3]
        fills = sample_colorscale(scene.colorscale, list((value - low) / span))
        hexagons = []
        for cx, cy, fill in zip(data.centre_x, data.centre_y, fills, strict=True):
            points = corners + [cx, cy]
            path = "M" + " L".join(f"{px:.10g},{py:.10g}" for px, py in points) + " Z"
            hexagons.append(
                {
                    "type": "path",
                    "xref": "x",
                    "yref": "y",
                    "path": path,
                    "fillcolor": fill,
                    "line": {"color": fill, "width": 0.4},
                    "layer": "below",
                }
            )
        # all at once: one add_shape for each cell copies the others, and takes minutes
        fig.update_layout(shapes=hexagons)
        colorbar: dict[str, Any] = {
            "title": {
                "text": label(
                    "viz.label.hex_bar_log" if use_log else "viz.label.hex_bar", scene.lang
                )
            },
            "thickness": 14,
            "outlinewidth": 0,
        }
        if use_log:
            powers = np.arange(np.ceil(low), np.floor(high) + 1)
            colorbar.update(
                tickmode="array", tickvals=list(powers), ticktext=[f"{10**p:g}" for p in powers]
            )
        fig.add_scatter(
            x=data.centre_x,
            y=data.centre_y,
            mode="markers",
            marker={
                "size": 14,
                "opacity": 0.0,
                "color": value,
                "cmin": low,
                "cmax": high,
                "colorscale": scene.colorscale,
                "showscale": True,
                "colorbar": colorbar,
            },
            customdata=data.count,
            hovertemplate=(
                f"{data.x_name} %{{x:.4g}}<br>{data.y_name} %{{y:.4g}}"
                "<br>%{customdata} observations<extra></extra>"
            ),
            showlegend=False,
        )
        fig.update_xaxes(
            range=[float(np.min(data.centre_x)) - w, float(np.max(data.centre_x)) + w],
            title_text=data.x_name,
        )
        fig.update_yaxes(
            range=[float(np.min(data.centre_y)) - h, float(np.max(data.centre_y)) + h],
            title_text=data.y_name,
        )
        scene.note(
            label(
                "viz.label.hex_note",
                scene.lang,
                n=data.n_obs,
                cells=data.count.size,
                r=data.correlation,
            )
        )
        scene.default_title = label("viz.label.hex_title", scene.lang, y=data.y_name, x=data.x_name)
        return fig


__all__ = ["hexbin_big"]
