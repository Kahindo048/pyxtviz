"""``scatter``, interactive: between-units and within-units scatter plots of x and y (plotly).

The plotly version of :func:`pyxtviz.scatter`: the same computation (``pyxtviz.data.scatter``), the
same arguments (``width`` and ``height`` in pixels instead of ``figsize``).  What the screen adds:
the coordinates of a point when the pointer is over it, and zoom.  A cloud of many points is drawn
with WebGL so that it stays fast.
"""

from __future__ import annotations

from math import sqrt
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.scatter import check_part
from pyxtviz.data.relations.scatter import scatter as compute
from pyxtviz.draw.points import point_style
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go

#: From this many points a cloud is drawn with WebGL (``Scattergl``), which stays fast.
WEBGL_FROM = 20_000


@register_interactive("scatter")
def scatter(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    part: Literal["between", "within", "both"] = "both",
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Scatter plot of ``y`` on ``x`` between units, within units, or both side by side.

    The between panel has one point per unit (the means over the rows where both variables are
    observed); the within panel has one point per observation (deviations from those means).
    Each panel carries its least-squares line and the slope and number of points, written on the
    figure instead of a legend.

    Parameters
    ----------
    panel
        The declared panel.
    x
        Name of the variable on the horizontal axis (a column or a Stata-style term).
    y
        Name of the variable on the vertical axis.
    part
        ``"between"``, ``"within"`` or ``"both"`` (default): the parts of the variation drawn.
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
        Accepted for uniformity; the fit is written on each panel.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``part`` is not ``"between"``, ``"within"`` or ``"both"``.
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
        parts = check_part(part, scene.lang)
        data = compute(panel, x, y, lang=scene.lang)
        fig = scene.subplots(
            1,
            len(parts),
            subplot_titles=[
                label(f"viz.label.scatter_{one}", scene.lang, name=data.x_name) for one in parts
            ],
            horizontal_spacing=0.1,
        )
        for index, one in enumerate(parts, start=1):
            points = data.between if one == "between" else data.within
            colour = scene.colors[0] if one == "between" else scene.colors[1 % len(scene.colors)]
            style = point_style(points.x.size)
            kind = fig.add_scattergl if points.x.size >= WEBGL_FROM else fig.add_scatter
            kind(
                x=points.x,
                y=points.y,
                mode="markers",
                name=one,
                marker={
                    "color": colour,
                    "size": round(sqrt(style.size) * PIXELS_PER_INCH / 72, 1),
                    "opacity": style.alpha,
                    "line": {"width": 0.6, "color": scene.theme.background},
                },
                hovertemplate=f"{data.x_name} = %{{x:.4g}}<br>{data.y_name} = %{{y:.4g}}"
                "<extra></extra>",
                showlegend=False,
                row=1,
                col=index,
            )
            if np.isfinite(points.slope):
                ends = np.array([np.min(points.x), np.max(points.x)])
                fig.add_scatter(
                    x=ends,
                    y=points.intercept + points.slope * ends,
                    mode="lines",
                    name=f"{one} fit",
                    line={"color": scene.theme.ink, "width": 2},
                    hoverinfo="skip",
                    showlegend=False,
                    row=1,
                    col=index,
                )
            suffix = "" if index == 1 else str(index)
            fig.add_annotation(
                text=label(
                    "viz.label.scatter_fit", scene.lang, slope=points.slope, n=points.x.size
                ),
                xref=f"x{suffix} domain",
                yref=f"y{suffix} domain",
                x=0.02,
                y=0.98,
                xanchor="left",
                yanchor="top",
                showarrow=False,
                font={"color": scene.theme.muted, "size": 11},
            )
            fig.update_xaxes(
                title_text=data.x_name
                if one == "between"
                else label("viz.label.scatter_deviation", scene.lang, name=data.x_name),
                row=1,
                col=index,
            )
            fig.update_yaxes(title_text=data.y_name, row=1, col=index)
        fig.update_annotations(font={"color": scene.theme.muted, "size": 12})
        return scene.fig


__all__ = ["scatter"]
