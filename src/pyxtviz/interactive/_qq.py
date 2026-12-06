"""The normal quantile plots of the interactive figures (``qq_between_within``, ``residual_qq``).

The plotly counterpart of :func:`pyxtviz.draw.qq.draw_qq`: one plot per sample, the sample on the
vertical axis against the normal quantiles on the horizontal one, the line ``y = x`` as the
reference, and a few figures in the corner.  The plots share their limits, centred on 0.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np

from pyxtviz.interactive._canvas import Scene
from pyxtviz.style.labels import label, p_text

if TYPE_CHECKING:
    from pyxtviz.data.diagnostics.residual_qq import QqPanel

__all__ = ["draw_qq"]


def draw_qq(
    scene: Scene,
    panels: Sequence[QqPanel],
    *,
    titles: Sequence[str],
    x_label: str,
    y_label: str,
) -> None:
    """Draw one normal quantile plot per panel on the scene.

    Parameters
    ----------
    scene
        The scene of the figure (its figure is replaced by one with one column per plot).
    panels
        The plots: quantiles of the normal and standardised order statistics.
    titles
        The title of each plot.
    x_label, y_label
        Labels of the axes (the vertical one only on the first plot).
    """
    fig = scene.subplots(
        1,
        len(panels),
        shared_xaxes=True,
        shared_yaxes=True,
        subplot_titles=list(titles),
        horizontal_spacing=0.06,
    )
    limit = max(
        1.05 * max(float(np.max(np.abs(p.sample))), float(np.max(np.abs(p.theoretical))))
        for p in panels
    )
    for column, part in enumerate(panels, start=1):
        scene.cloud(
            part.theoretical,
            part.sample,
            scene.colors[0],
            "normal quantile %{x:.2f}<br>sample %{y:.2f}<extra></extra>",
            row=1,
            col=column,
        )
        fig.add_scatter(
            x=[-limit, limit],
            y=[-limit, limit],
            mode="lines",
            line={"color": scene.theme.muted, "width": 1.2},
            hoverinfo="skip",
            showlegend=False,
            row=1,
            col=column,
        )
        text = label(
            "viz.label.qq_stats",
            scene.lang,
            n=part.n,
            skew=part.skewness,
            kurt=part.excess_kurtosis,
            p=p_text(part.pvalue),
        )
        fig.add_annotation(
            text=text.replace("\n", "<br>"),
            xref="x domain",
            yref="y domain",
            x=0.04,
            y=0.96,
            xanchor="left",
            yanchor="top",
            align="left",
            showarrow=False,
            font={"color": scene.theme.muted, "size": 11},
            row=1,
            col=column,
        )
        fig.update_xaxes(range=[-limit, limit], title_text=x_label, row=1, col=column)
    fig.update_yaxes(range=[-limit, limit])
    fig.update_yaxes(title_text=y_label, row=1, col=1)
    fig.update_annotations(
        selector={"yref": "paper"}, font={"size": 12, "color": scene.theme.muted}
    )
