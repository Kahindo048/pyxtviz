"""Quantile-quantile plots side by side on the same scale (layer 4).

Each plot is a square with the sample on the vertical axis and the normal quantiles on the
horizontal one, the line ``y = x`` as the reference and a few figures in the corner.  The plots
share their limits, which are centred on 0, so that a unit means the same thing on every axis.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import Lang, register_messages

from pyxtviz.draw.points import point_style
from pyxtviz.style.labels import label, p_text

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure, SubFigure

    from pyxtviz.data.diagnostics.residual_qq import QqPanel

__all__ = ["draw_qq"]

register_messages(
    "viz",
    {
        "viz.label.qq_stats": {
            "en": "n = {n}\nskewness {skew:.2f}\nexcess kurtosis {kurt:.2f}\nJarque-Bera p {p}",
            "fr": "n = {n}\nasymétrie {skew:.2f}\nkurtosis excédentaire {kurt:.2f}\n"
            "Jarque-Bera p {p}",
        },
    },
)


def draw_qq(
    fig: Figure | SubFigure,
    panels: Sequence[QqPanel],
    *,
    titles: Sequence[str],
    x_label: str,
    y_label: str,
    color: str,
    line_color: str,
    text_color: str,
    lang: Lang | None = None,
) -> np.ndarray:
    """Draw one quantile-quantile plot per panel, side by side.

    Parameters
    ----------
    fig
        The figure (or sub-figure) to draw in.
    panels
        The plots: quantiles of the normal and standardised order statistics.
    titles
        The title of each plot.
    x_label, y_label
        Labels of the axes (the vertical one only on the first plot).
    color
        Colour of the points.
    line_color
        Colour of the reference line.
    text_color
        Colour of the text in the corner (the count, the moments and the Jarque-Bera test).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).

    Returns
    -------
    numpy.ndarray
        The axes, one per plot.
    """
    axes: np.ndarray = np.atleast_1d(fig.subplots(1, len(panels), sharex=True, sharey=True))
    limit = max(
        1.05 * max(float(np.max(np.abs(p.sample))), float(np.max(np.abs(p.theoretical))))
        for p in panels
    )
    for ax, part, title in zip(axes, panels, titles, strict=True):
        style = point_style(part.theoretical.size)
        ax.scatter(
            part.theoretical,
            part.sample,
            s=style.size,
            alpha=style.alpha,
            color=color,
            edgecolors="none",
            rasterized=style.rasterized,
            zorder=3,
        )
        ax.axline((0.0, 0.0), slope=1.0, color=line_color, linewidth=0.9, zorder=2)
        ax.set_xlim(-limit, limit)
        ax.set_ylim(-limit, limit)
        ax.set_box_aspect(1.0)  # a square: a unit on x is a unit on y
        ax.set_title(title, fontsize="small")
        ax.set_xlabel(x_label)
        text = label(
            "viz.label.qq_stats",
            lang,
            n=part.n,
            skew=part.skewness,
            kurt=part.excess_kurtosis,
            p=p_text(part.pvalue),
        )
        _corner_text(ax, text, text_color)
    axes[0].set_ylabel(y_label)
    return axes


def _corner_text(ax: Axes, text: str, color: str) -> None:
    ax.text(
        0.04,
        0.96,
        text,
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize="small",
        color=color,
        linespacing=1.3,
    )
