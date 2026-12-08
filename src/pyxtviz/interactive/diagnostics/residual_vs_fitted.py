"""``residual_vs_fitted``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.residual_vs_fitted`: the computation is the same
(``pyxtviz.data.residual_vs_fitted``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.residual_vs_fitted import BINS
from pyxtviz.data.diagnostics.residual_vs_fitted import residual_vs_fitted as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("residual_vs_fitted")
def residual_vs_fitted(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    bins: int = BINS,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the residuals against the fitted values, with their mean and spread by group.

    Parameters
    ----------
    panel
        The declared panel.
    x
        The column of fitted values (added to the panel with ``with_frame``), on the horizontal
        axis.
    y
        The column of residuals, on the vertical axis.
    bins
        Groups of fitted values, from 2 to 200 (default 20).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the cloud, the
        second the group means.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note under the graph explains the dots and the band.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``bins`` is not a whole number from 2 to 200, or too few rows have both columns.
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
        data = compute(panel, x, y, bins=bins, time=time, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        cloud, strong = scene.colors[0], scene.colors[1 % len(scene.colors)]
        scene.cloud(
            data.x,
            data.y,
            cloud,
            f"{data.x_name} %{{x:.4g}}<br>{data.y_name} %{{y:.4g}}<extra></extra>",
        )
        known = np.isfinite(data.bin_sd)
        scene.band(
            data.bin_x[known],
            (data.bin_mean - data.bin_sd)[known],
            (data.bin_mean + data.bin_sd)[known],
            strong,
            opacity=0.15,
        )
        scene.hline(0.0, theme.ink, dash="solid", width=1.4, above=True)
        bar = np.isfinite(data.bin_se)
        fig.add_scatter(
            x=data.bin_x,
            y=data.bin_mean,
            mode="markers",
            marker={"color": strong, "size": 10, "line": {"color": theme.background, "width": 1}},
            error_y={
                "type": "data",
                "array": np.where(bar, 1.96 * np.nan_to_num(data.bin_se), 0.0),
                "color": strong,
                "thickness": 1.8,
                "width": 0,
            },
            customdata=np.column_stack([data.bin_n, data.bin_sd]),
            hovertemplate=(
                f"{data.x_name} %{{x:.4g}}<br>mean residual %{{y:.4g}}"
                "<br>sd %{customdata[1]:.4g}<br>%{customdata[0]} observations<extra></extra>"
            ),
            showlegend=False,
        )
        fig.update_xaxes(title_text=label("viz.label.rvf_x", scene.lang, name=data.x_name))
        fig.update_yaxes(title_text=label("viz.label.rvf_y", scene.lang, name=data.y_name))
        scene.note(
            label(
                "viz.label.rvf_note",
                scene.lang,
                bins=data.bin_n.size,
                size=int(round(data.n_obs / data.bin_n.size)),
                off=data.n_off,
            ),
            y=-0.2,
        )
        scene.default_title = label("viz.label.rvf_title", scene.lang)
        return fig


__all__ = ["residual_vs_fitted"]
