"""``gap_types``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.gap_types`: the computation is the same
(``pyxtviz.data.gap_types``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.gap_types import COMPLETE
from pyxtviz.data.structure.gap_types import gap_types as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.structure.gap_types import type_label
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("gap_types")
def gap_types(
    panel: ExtendedPanelLike,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the types of absence of the units and the length of the internal gaps.

    Parameters
    ----------
    panel
        The declared panel.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title (how many units are not observed in every period),
        a text, or ``""`` for none.
    legend
        Accepted for uniformity; the bars are named on the axis and need no legend.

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
        data = compute(panel, lang=scene.lang)
        theme = scene.theme
        fig = scene.subplots(1, 2, column_widths=[0.6, 0.4], horizontal_spacing=0.14)
        scene.height_for_rows(round(0.9 * theme.panel_height * PIXELS_PER_INCH), extra=0)
        k = len(data.types)
        percent = 100.0 * data.share
        names = [type_label(kind, scene.lang) for kind in data.types]
        fig.add_bar(
            y=names,
            x=percent,
            orientation="h",
            marker={
                "color": [
                    theme.grey if kind == COMPLETE else scene.colors[0] for kind in data.types
                ]
            },
            text=[
                " " + label("viz.label.gap_bar", scene.lang, n=int(data.units[i]), share=percent[i])
                for i in range(k)
            ],
            textposition="outside",
            cliponaxis=False,
            textfont={"color": theme.muted, "size": 11},
            hovertemplate="%{y}<br>%{x:.1f} %<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.update_yaxes(autorange="reversed", showgrid=False, row=1, col=1)
        fig.update_xaxes(
            range=[0, max(100.0 * float(data.share.max()) * 1.4, 1.0)],
            title_text=label("viz.label.gap_share", scene.lang),
            row=1,
            col=1,
        )
        fig.add_annotation(
            text=label("viz.label.gap_lengths", scene.lang),
            xref="x2 domain",
            yref="paper",
            x=0,
            y=1.1,
            xanchor="left",
            showarrow=False,
            font={"color": theme.muted, "size": 12},
        )
        if data.n_gaps:
            fig.add_bar(
                x=data.gap_lengths,
                y=data.gap_counts,
                width=0.7,
                marker={"color": scene.colors[1 % len(scene.colors)]},
                hovertemplate="%{x} periods: %{y} gaps<extra></extra>",
                showlegend=False,
                row=1,
                col=2,
            )
            longest = float(np.max(data.gap_lengths))
            fig.update_xaxes(
                range=[0.4, max(longest, 3.0) + 0.6],
                dtick=1,
                showgrid=False,
                title_text=label("viz.label.gap_length_axis", scene.lang),
                row=1,
                col=2,
            )
            fig.update_yaxes(
                title_text=label("viz.label.gap_count_axis", scene.lang),
                tickformat="d",
                row=1,
                col=2,
            )
        else:
            fig.update_xaxes(visible=False, row=1, col=2)
            fig.update_yaxes(visible=False, row=1, col=2)
            fig.add_annotation(
                text=label("viz.label.gap_none", scene.lang),
                xref="x2 domain",
                yref="y2 domain",
                x=0.5,
                y=0.5,
                showarrow=False,
                font={"color": theme.muted, "size": 12},
            )
        scene.default_title = label(
            "viz.label.gap_title",
            scene.lang,
            incomplete=data.n_units - data.n_complete,
            n=data.n_units,
            periods=data.n_periods,
        )
        return fig


__all__ = ["gap_types"]
