"""``level_shifts``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.level_shifts`: the computation is the same
(``pyxtviz.data.level_shifts``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.level_shifts import level_shifts as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("level_shifts")
def level_shifts(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    window: int = 3,
    threshold: float = 5.0,
    influence: float = 3.0,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the weight of the units in the within variation and their level shifts.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column; when omitted, the first numeric variable that changes over time.
    window
        Periods before and after a date that are compared (default 3).
    threshold
        Absolute score above which a unit is flagged (default 5).
    influence
        A unit is influential when its share of the within variation is at least this many times
        the average share (default 3).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the units
        and the influential units.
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
        If ``window`` is below 2, ``threshold`` or ``influence`` is not positive, or no unit can
        be scored.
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
            window=window,
            threshold=threshold,
            influence=influence,
            lang=scene.lang,
        )
        theme = scene.theme
        k, m = data.share.size, data.shift.size
        fig = scene.subplots(
            1,
            2,
            column_widths=[1.2, 1.0],
            subplot_titles=[
                label("viz.label.ls_left", scene.lang, n=data.n_influential),
                label("viz.label.ls_right", scene.lang, n=data.n_flagged) if m else "",
            ],
            horizontal_spacing=0.2,
        )
        scene.height_for_rows(
            round(max(theme.panel_height, 1.5 + 0.22 * max(k, 4)) * PIXELS_PER_INCH), extra=0
        )
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        rows = np.arange(k)
        fig.add_bar(
            y=rows,
            x=100 * data.share,
            orientation="h",
            width=0.7,
            marker={"color": [second if flag else first for flag in data.influential]},
            customdata=[str(u) for u in data.share_labels],
            hovertemplate="%{customdata}<br>%{x:.1f} %<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.add_shape(
            type="line",
            xref="x",
            yref="y domain",
            x0=100.0 / data.n_scored,
            x1=100.0 / data.n_scored,
            y0=0,
            y1=1,
            line={"color": theme.ink, "width": 1, "dash": "dot"},
            row=1,
            col=1,
        )
        fig.update_yaxes(
            range=[k - 0.5, -0.5],
            tickmode="array",
            tickvals=list(rows),
            ticktext=[str(u) for u in data.share_labels],
            showgrid=False,
            row=1,
            col=1,
        )
        fig.update_xaxes(title_text=label("viz.label.ls_share", scene.lang), row=1, col=1)
        if m == 0:
            fig.update_xaxes(visible=False, row=1, col=2)
            fig.update_yaxes(visible=False, row=1, col=2)
            fig.add_annotation(
                text=label("viz.label.ls_none", scene.lang, threshold=data.threshold),
                xref="x2 domain",
                yref="y2 domain",
                x=0.5,
                y=0.5,
                showarrow=False,
                font={"color": theme.muted, "size": 12},
            )
        else:
            order = np.arange(m)
            periods = [str(p) for p in panel.calendar.labels(data.shift_period)]
            stems_x: list[float | None] = []
            stems_y: list[float | None] = []
            for row, value in enumerate(data.shift):
                stems_x += [0.0, float(value), None]
                stems_y += [row, row, None]
            fig.add_scatter(
                x=stems_x,
                y=stems_y,
                mode="lines",
                line={"color": first, "width": 2},
                hoverinfo="skip",
                showlegend=False,
                row=1,
                col=2,
            )
            fig.add_scatter(
                x=data.shift,
                y=order,
                mode="markers+text",
                text=periods,
                textposition=["middle right" if v >= 0 else "middle left" for v in data.shift],
                textfont={"color": theme.muted, "size": 10},
                customdata=[str(u) for u in data.shift_labels],
                marker={"color": first, "size": 9, "line": {"color": theme.background, "width": 1}},
                hovertemplate="%{customdata}<br>%{text}<br>shift %{x:.4g}<extra></extra>",
                showlegend=False,
                row=1,
                col=2,
            )
            scene.vline(0.0, theme.ink, width=0.8, row=1, col=2)
            fig.update_yaxes(
                range=[m - 0.5, -0.5],
                tickmode="array",
                tickvals=list(order),
                ticktext=[str(u) for u in data.shift_labels],
                showgrid=False,
                row=1,
                col=2,
            )
            fig.update_xaxes(title_text=label("viz.label.ls_shift", scene.lang), row=1, col=2)
        fig.update_annotations(selector={"yref": "paper"}, font={"size": 12, "color": theme.muted})
        scene.default_title = label("viz.label.lsh_title", scene.lang, name=data.variable)
        return fig


__all__ = ["level_shifts"]
