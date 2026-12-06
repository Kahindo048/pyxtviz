"""``partial_regression``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.partial_regression`: the computation is the same
(``pyxtviz.data.partial_regression``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.partial_regression import partial_regression as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("partial_regression")
def partial_regression(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    controls: Sequence[str] = (),
    unit_effects: bool = True,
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
    """Draw the residuals of ``y`` against the residuals of ``x`` given controls.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variable of interest and of the outcome (required).
    controls
        Names of the variables to hold constant (possibly none).
    unit_effects
        Also take out a constant per unit (default ``True``).
    sample_seed
        Seed of the sample of rows drawn when there are more than 20 000.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the points.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the lines.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, too few rows are complete, or the controls explain ``x``
        entirely.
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
            controls=controls,
            unit_effects=unit_effects,
            sample_seed=sample_seed,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        scene.hline(0.0, theme.grid, dash="solid", width=0.8)
        scene.vline(0.0, theme.grid, width=0.8)
        scene.cloud(
            data.ex,
            data.ey,
            scene.colors[0],
            f"{data.x_name} residual %{{x:.4g}}<br>{data.y_name} residual %{{y:.4g}}"
            "<extra></extra>",
        )
        ends = np.array([np.min(data.ex), np.max(data.ex)])
        if np.isfinite(data.raw_slope):
            fig.add_scatter(
                x=ends,
                y=data.raw_slope * ends,
                mode="lines",
                line={"color": theme.muted, "width": 1.2, "dash": "dot"},
                hoverinfo="skip",
                showlegend=False,
            )
        fig.add_scatter(
            x=ends,
            y=data.slope * ends,
            mode="lines",
            line={"color": theme.ink, "width": 2},
            hoverinfo="skip",
            showlegend=False,
        )
        given = (
            [*data.controls, label("viz.label.pr_units", scene.lang)]
            if data.unit_effects
            else list(data.controls)
        )
        given_text = ", ".join(given) or label("viz.label.pr_nothing", scene.lang)
        fig.update_xaxes(
            title_text=label("viz.label.pr_x", scene.lang, name=data.x_name, given=given_text)
        )
        fig.update_yaxes(
            title_text=label("viz.label.pr_y", scene.lang, name=data.y_name, given=given_text)
        )
        scene.note(
            label(
                "viz.label.pr_note",
                scene.lang,
                slope=data.slope,
                se=data.std_error,
                raw=data.raw_slope,
                r=data.partial_r,
                n=data.n,
            )
        )
        scene.default_title = label("viz.label.pr_title", scene.lang, y=data.y_name, x=data.x_name)
        return fig


__all__ = ["partial_regression"]
