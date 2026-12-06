"""``boxplot_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.boxplot_by_unit`: the computation is the same
(``pyxtviz.data.boxplot_by_unit``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.boxplot_by_unit import boxplot_by_unit as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
    with_opacity,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.distribution.boxplot_by_unit import _NAMED_SMALL
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("boxplot_by_unit")
def boxplot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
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
    """Draw a box plot of the values of a variable for each unit of a sample.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 30).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour (they are always drawn).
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
        Accepted for uniformity; the dotted line is named on the figure.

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
            variable,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = data.order.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.3 + 0.2 * k) * PIXELS_PER_INCH), extra=0
        )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = scene.colors
        names = [str(unit) for unit in data.labels]
        for row, code in enumerate(data.order):
            colour = (
                colours[(1 + marked[int(code)]) % len(colours)]
                if int(code) in marked
                else colours[0]
            )
            fig.add_box(
                y=[names[row]],
                orientation="h",
                q1=[data.q1[row]],
                median=[data.median[row]],
                q3=[data.q3[row]],
                lowerfence=[data.whisker_low[row]],
                upperfence=[data.whisker_high[row]],
                name=names[row],
                marker={"color": colour},
                line={"color": colour, "width": 1.2},
                fillcolor=with_opacity(colour, 0.6),
                hoverinfo="x",
                showlegend=False,
            )
        if data.outlier_row.size:
            fig.add_scatter(
                x=data.outlier_value,
                y=[names[int(r)] for r in data.outlier_row],
                mode="markers",
                marker={"color": theme.muted, "size": 4},
                hovertemplate="%{y}<br>%{x:.4g}<extra></extra>",
                showlegend=False,
            )
        scene.vline(float(data.pooled_median), theme.ink, dash="dot")
        fig.add_annotation(
            text=label("viz.label.bu_pooled", scene.lang),
            xref="x",
            yref="y domain",
            x=float(data.pooled_median),
            y=1.0,
            yanchor="bottom",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        fig.update_yaxes(
            type="category",
            categoryorder="array",
            categoryarray=names,
            autorange="reversed",
            showgrid=False,
            tickfont={"size": 9 if k > _NAMED_SMALL else 12},
            title_text=label("viz.label.bu_units", scene.lang),
        )
        fig.update_xaxes(title_text=data.variable)
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.08,
        )
        scene.default_title = label("viz.label.bu_title", scene.lang, name=data.variable)
        return fig


__all__ = ["boxplot_by_unit"]
