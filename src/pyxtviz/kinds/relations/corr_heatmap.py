"""``corr_heatmap``: the overall, between and within correlations, side by side.

Three matrices on one colour scale from -1 to 1 (blue to vermilion, readable by colour-blind
readers): the correlation of the observations as they are, of the unit means (between units), and
of the deviations from the unit means (within units).  The same pair can be strongly related
between units and not at all within them: a fixed-effects estimator uses only the third matrix.
Cells hold the number when there are few variables; a grey cell has no correlation (a constant
variable, or fewer than two points).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.colors import to_rgb
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.corr_heatmap import corr_heatmap as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ch_overall": {"en": "Overall", "fr": "Globale"},
        "viz.label.ch_between": {"en": "Between units", "fr": "Entre les unités"},
        "viz.label.ch_within": {"en": "Within units", "fr": "Au sein des unités"},
        "viz.label.ch_bar": {"en": "Correlation", "fr": "Corrélation"},
        "viz.label.ch_title": {
            "en": "Correlation of {k} variables",
            "fr": "Corrélation de {k} variables",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "What are the overall, between and within correlations, side by side?",
        "fr": "Quelles sont les corrélations globale, between et within, côte à côte ?",
    },
    summary="Three correlation matrices: overall, between units and within units.",
    wave=1,
    gallery=(
        GalleryExample(
            "corr_heatmap",
            "Overall, between and within correlations of five variables.",
            (["growth", "income", "regime", "wage", "trade"],),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("xtcorr",),
    stata="correlate after xtdata",
)

#: With more variables than this, the numbers are not written in the cells.
_NUMBERS_UP_TO = 8


@register_kind("corr_heatmap", SPEC)
def corr_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the overall, between and within correlations of some variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A diverging palette (default ``blue_vermilion``); other kinds are ignored here.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If fewer than two variables are given or can be chosen.
    """
    with open_canvas(
        "corr_heatmap",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variables, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        k = len(data.names)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.5 * theme_in_use.width + 0.1 * k)
        axes = fig.subplots(1, 3, sharey=True)
        cmap = canvas.diverging_cmap.with_extremes(bad=theme_in_use.grid)
        image = None
        for ax, kind in zip(axes, ("overall", "between", "within"), strict=True):
            matrix = data.corr[kind]
            image = ax.imshow(
                np.ma.masked_invalid(matrix),
                cmap=cmap,
                vmin=-1.0,
                vmax=1.0,
                interpolation="nearest",
            )
            ax.set_title(label(f"viz.label.ch_{kind}", canvas.lang), fontsize="small")
            ax.set_xticks(range(k), data.names, rotation=90, fontsize="small")
            ax.grid(False)
            ax.tick_params(length=0)
            for spine in ax.spines.values():
                spine.set_visible(False)
            if k <= _NUMBERS_UP_TO:
                for i in range(k):
                    for j in range(k):
                        value = matrix[i, j]
                        shade = cmap(0.5 * (np.nan_to_num(value) + 1.0))
                        dark = (
                            np.nan_to_num(value) != 0
                            and sum(
                                w * c
                                for w, c in zip((0.299, 0.587, 0.114), to_rgb(shade), strict=True)
                            )
                            < 0.55
                        )
                        ax.text(
                            j,
                            i,
                            "." if np.isnan(value) else f"{value:.2f}",
                            ha="center",
                            va="center",
                            fontsize="x-small",
                            color="#ffffff" if dark else theme_in_use.ink,
                        )
        axes[0].set_yticks(range(k), data.names, fontsize="small")
        assert image is not None
        bar = fig.colorbar(image, ax=list(axes), shrink=0.8, pad=0.02, fraction=0.03)
        bar.set_ticks([-1.0, 0.0, 1.0], labels=["-1", "0", "1"])
        bar.set_label(label("viz.label.ch_bar", canvas.lang))
        bar.outline.set_visible(False)
        canvas.default_title = label("viz.label.ch_title", canvas.lang, k=k)
        return fig


__all__ = ["corr_heatmap"]
