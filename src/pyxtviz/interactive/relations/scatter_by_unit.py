"""``scatter_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.scatter_by_unit`: the computation is the same
(``pyxtviz.data.scatter_by_unit``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import sqrt
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.scatter_by_unit import scatter_by_unit as compute
from pyxtviz.draw.points import point_style
from pyxtviz.interactive._canvas import HOVER_TEXT, PIXELS_PER_INCH, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("scatter_by_unit")
def scatter_by_unit(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the points and the regression line of ``y`` on ``x`` for each unit of a sample.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and the vertical axis (columns or Stata-style
        terms).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean of ``y``) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 12).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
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
        Accepted for uniformity; the note under the axes names the lines.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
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
            x,
            y,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        fits = [fit for fit in data.units if fit.x.size]
        every_x = np.concatenate([u.x for u in data.units]) if data.units else np.empty(0)
        every_y = np.concatenate([u.y for u in data.units]) if data.units else np.empty(0)
        style = point_style(int(every_x.size))
        diameter = round(sqrt(style.size) * PIXELS_PER_INCH / 72, 1)
        hover = (
            f"<b>%{{text}}</b><br>{data.x_name} %{{x:.4g}}<br>{data.y_name} %{{y:.4g}}"
            "<extra></extra>"
        )
        grey = [fit for fit in fits if fit.code not in marked]
        if grey:
            fig.add_scatter(
                x=np.concatenate([fit.x for fit in grey]),
                y=np.concatenate([fit.y for fit in grey]),
                text=[str(fit.label) for fit in grey for _ in range(fit.x.size)],
                mode="markers",
                marker={
                    "color": theme.grey,
                    "size": round(0.78 * diameter, 1),
                    "opacity": min(style.alpha, 0.5),
                    "line": {"width": 0},
                },
                hovertemplate=hover,
                showlegend=False,
            )
            lines = [
                (
                    np.array([np.min(fit.x), np.max(fit.x)]),
                    fit.intercept + fit.slope * np.array([np.min(fit.x), np.max(fit.x)]),
                    str(fit.label),
                )
                for fit in grey
                if np.isfinite(fit.slope)
            ]
            line_x, line_y, line_text = join_lines(lines)
            if line_x:
                fig.add_scatter(
                    x=line_x,
                    y=line_y,
                    text=line_text,
                    mode="lines",
                    line={"color": theme.grey, "width": 1},
                    opacity=0.7,
                    hovertemplate=HOVER_TEXT,
                    name="",
                    showlegend=False,
                )
        for fit in fits:
            if fit.code not in marked:
                continue
            colour = scene.colors[(1 + marked[fit.code]) % len(scene.colors)]
            text = str(fit.label)
            fig.add_scatter(
                x=fit.x,
                y=fit.y,
                text=[text] * fit.x.size,
                mode="markers",
                marker={"color": colour, "size": diameter, "opacity": 0.9, "line": {"width": 0}},
                hovertemplate=hover,
                name=text,
                showlegend=False,
            )
            if np.isfinite(fit.slope):
                ends = np.array([np.min(fit.x), np.max(fit.x)])
                fig.add_scatter(
                    x=ends,
                    y=fit.intercept + fit.slope * ends,
                    mode="lines",
                    line={"color": colour, "width": 2},
                    hoverinfo="skip",
                    showlegend=False,
                )
                fig.add_annotation(
                    x=float(ends[1]),
                    y=float(fit.intercept + fit.slope * ends[1]),
                    text=text,
                    showarrow=False,
                    xanchor="left",
                    xshift=4,
                    font={"color": colour, "size": 12},
                )
        if every_x.size:
            low, high = float(np.min(every_x)), float(np.max(every_x))
            pad = 0.05 * ((high - low) or 1.0)
            reach = np.array([low - pad, high + pad])
        else:
            reach = np.array([0.0, 1.0])
        fig.add_scatter(
            x=reach,
            y=data.pooled_intercept + data.pooled_slope * reach,
            mode="lines",
            line={"color": theme.ink, "width": 1.5, "dash": "dash"},
            hoverinfo="skip",
            showlegend=False,
        )
        if np.isfinite(data.within_slope) and every_x.size:
            centre_x, centre_y = float(np.mean(every_x)), float(np.mean(every_y))
            fig.add_scatter(
                x=reach,
                y=centre_y + data.within_slope * (reach - centre_x),
                mode="lines",
                line={"color": theme.ink, "width": 1.5, "dash": "dot"},
                hoverinfo="skip",
                showlegend=False,
            )
        fig.update_xaxes(range=[float(reach[0]), float(reach[1])], title_text=data.x_name)
        fig.update_yaxes(title_text=data.y_name)
        notes = [
            label("viz.label.sbu_pooled", scene.lang, slope=data.pooled_slope),
            label("viz.label.sbu_within", scene.lang, slope=data.within_slope),
        ]
        sampled = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
        )
        scene.note("; ".join([*notes, *([sampled] if sampled else [])]))
        scene.default_title = label("viz.label.sbu_title", scene.lang, x=data.x_name, y=data.y_name)
        return fig


__all__ = ["scatter_by_unit"]
