"""``missing_pattern``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.missing_pattern`: the computation is the same
(``pyxtviz.data.missing_pattern``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.missing_pattern import missing_pattern as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("missing_pattern")
def missing_pattern(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the patterns of missing variables and the number of rows of each.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).  A variable never missing is named in the note.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the figure has no legend.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the panel has no numeric variable or the time window holds no observation.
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
        data = compute(panel, variables, time=time, lang=scene.lang)
        theme = scene.theme
        scene.default_title = label("viz.label.mp_title", scene.lang)
        never = (
            label("viz.label.mp_never", scene.lang, names=", ".join(data.complete_variables))
            if data.complete_variables and data.any_missing
            else ""
        )
        if not data.any_missing:
            fig = scene.fig
            fig.update_xaxes(visible=False)
            fig.update_yaxes(visible=False)
            fig.add_annotation(
                text=label(
                    "viz.label.mp_none", scene.lang, names=", ".join(data.complete_variables)
                ),
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font={"color": theme.muted, "size": 13},
            )
            return fig
        k, m = len(data.names), data.counts.size
        fig = scene.subplots(
            2,
            2,
            column_widths=[4.0, 1.5],
            row_heights=[2.2, max(k, 2) * 0.6],
            shared_xaxes="columns",
            shared_yaxes="rows",
            horizontal_spacing=0.04,
            vertical_spacing=0.04,
        )
        scene.height_for_rows(
            round(max(0.7 * theme.panel_height, 2.6 + 0.24 * k) * PIXELS_PER_INCH), extra=0
        )
        x = np.arange(m)
        fig.add_bar(
            x=x,
            y=data.counts,
            width=0.7,
            marker={"color": scene.colors[0]},
            text=[str(int(c)) for c in data.counts],
            textposition="outside",
            textfont={"color": theme.muted, "size": 10},
            hovertemplate="pattern %{x}<br>%{y} rows<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        rows = np.arange(k)
        grid_x, grid_y = np.meshgrid(x, rows)
        fig.add_scatter(
            x=grid_x.ravel(),
            y=grid_y.ravel(),
            mode="markers",
            marker={"color": theme.grid, "size": 8},
            hoverinfo="skip",
            showlegend=False,
            row=2,
            col=1,
        )
        hit_x: list[float] = []
        hit_y: list[float] = []
        hit_name: list[str] = []
        join_x: list[float | None] = []
        join_y: list[float | None] = []
        for column in range(m):
            hit = np.flatnonzero(data.patterns[column])
            hit_x += [column] * hit.size
            hit_y += hit.tolist()
            hit_name += [str(data.names[i]) for i in hit]
            if hit.size > 1:
                join_x += [column, column, None]
                join_y += [int(np.min(hit)), int(np.max(hit)), None]
        fig.add_scatter(
            x=join_x,
            y=join_y,
            mode="lines",
            line={"color": theme.ink, "width": 1.5},
            hoverinfo="skip",
            showlegend=False,
            row=2,
            col=1,
        )
        fig.add_scatter(
            x=hit_x,
            y=hit_y,
            text=hit_name,
            mode="markers",
            marker={"color": theme.ink, "size": 10},
            hovertemplate="%{text} is missing<br>in pattern %{x}<extra></extra>",
            showlegend=False,
            row=2,
            col=1,
        )
        fig.add_bar(
            y=rows,
            x=data.n_missing,
            orientation="h",
            width=0.6,
            marker={"color": scene.colors[1 % len(scene.colors)]},
            customdata=[str(n) for n in data.names],
            hovertemplate="%{customdata}: %{x} missing<extra></extra>",
            showlegend=False,
            row=2,
            col=2,
        )
        fig.update_yaxes(
            range=[0, 1.15 * float(np.max(data.counts))],
            title_text=label("viz.label.mp_rows", scene.lang),
            row=1,
            col=1,
        )
        fig.update_xaxes(visible=False, range=[-0.6, m - 0.4], row=1, col=1)
        fig.update_xaxes(visible=False, range=[-0.6, m - 0.4], showgrid=False, row=2, col=1)
        fig.update_yaxes(
            range=[k - 0.5, -0.5],  # the most often missing variable on top
            tickmode="array",
            tickvals=list(rows),
            ticktext=[str(n) for n in data.names],
            showgrid=False,
            row=2,
            col=1,
        )
        fig.update_xaxes(
            title_text=label("viz.label.mp_missing", scene.lang), showgrid=False, row=2, col=2
        )
        fig.update_yaxes(showticklabels=False, showgrid=False, row=2, col=2)
        fig.update_xaxes(visible=False, row=1, col=2)
        fig.update_yaxes(visible=False, row=1, col=2)
        note = label(
            "viz.label.mp_note",
            scene.lang,
            complete=data.n_complete,
            rows=data.n_rows,
            more=(
                label(
                    "viz.label.mp_more",
                    scene.lang,
                    patterns=data.n_other_patterns,
                    n=data.n_other,
                )
                if data.n_other_patterns
                else ""
            )
            + never,
        )
        fig.add_annotation(
            text=note.replace("; ", "<br>"),
            xref="x2 domain",
            yref="y2 domain",
            x=0,
            y=1,
            xanchor="left",
            yanchor="top",
            align="left",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
            row=1,
            col=2,
        )
        return fig


__all__ = ["missing_pattern"]
