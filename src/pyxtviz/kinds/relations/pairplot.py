"""``pairplot``: how do all the variables relate two by two, overall, between and within units.

A matrix of panels, as ``seaborn.pairplot`` draws, with what a panel adds.  Below the diagonal, the
scatter plot of each pair: grey dots are the observations, coloured dots the unit means (one per
unit, the between relation).  Above, the three correlations of the pair: overall, between units and
within units (the deviations from each unit's mean).  On the diagonal, the histogram of each
variable.  A pair whose overall and within correlations differ is one where the unit effects
matter.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.pairplot import MAX_POINTS
from pyxtviz.data.relations.pairplot import pairplot as compute
from pyxtviz.draw.points import point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.pp_overall": {"en": "overall {r}", "fr": "globale {r}"},
        "viz.label.pp_between": {"en": "between {r}", "fr": "between {r}"},
        "viz.label.pp_within": {"en": "within {r}", "fr": "within {r}"},
        "viz.label.pp_title": {
            "en": "{k} variables, two by two",
            "fr": "{k} variables, deux à deux",
        },
        "viz.label.pp_note": {
            "en": "grey: observations; colour: unit means",
            "fr": "gris : observations ; couleur : moyennes par unité",
        },
        "viz.label.pp_sampled": {
            "en": "; {drawn} of {n} observations drawn",
            "fr": " ; {drawn} observations sur {n} dessinées",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "How do all the variables relate two by two: overall, between units, within units?",
        "fr": "Comment toutes les variables se relient-elles deux à deux : globalement, entre les "
        "unités, au sein des unités ?",
    },
    summary="A matrix of scatter plots, with overall, between and within correlations.",
    wave=1,
    gallery=(
        GalleryExample(
            "pairplot",
            "Four variables two by two: observations, unit means, and the three correlations.",
            (["growth", "income", "wage", "trade"],),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("between", "within", "xtcorr"),
)


def _limits(values: np.ndarray) -> tuple[float, float]:
    """Return the range of the finite values, widened by 5 % (a unit range for a constant)."""
    seen = values[np.isfinite(values)]
    if seen.size == 0:
        return 0.0, 1.0
    low, high = float(np.min(seen)), float(np.max(seen))
    pad = 0.05 * (high - low) if high > low else 0.5
    return low - pad, high + pad


@register_kind("pairplot", SPEC)
def pairplot(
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
    """Draw a matrix of scatter plots with the overall, between and within correlations.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most five, with a warning if there are more).
    figsize
        ``(width, height)`` in inches (default: a square the width of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note under the matrix says what the dots are.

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
        "pairplot",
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
            side = theme_in_use.width
            fig.set_size_inches(side, 0.95 * side)
        grid = fig.subplots(k, k, squeeze=False)
        grey, accent = theme_in_use.grey, canvas.colors[1 % len(canvas.colors)]
        lims = [_limits(data.sample[:, j]) for j in range(k)]
        style = point_style(data.n_drawn)
        for i in range(k):
            for j in range(k):
                ax = grid[i][j]
                ax.grid(False)
                if i == j:  # the histogram of the variable
                    ax.bar(
                        data.hist_edges[j][:-1],
                        data.hist_counts[j],
                        width=np.diff(data.hist_edges[j]),
                        align="edge",
                        color=canvas.colors[0],
                        alpha=0.8,
                        linewidth=0,
                    )
                    ax.set_xlim(*lims[j])
                    ax.set_yticks([])
                elif i > j:  # observations and unit means of the pair
                    ax.scatter(
                        data.sample[:, j],
                        data.sample[:, i],
                        s=min(style.size, 6.0),
                        color=grey,
                        alpha=min(style.alpha, 0.5),
                        linewidth=0,
                        rasterized=style.rasterized,
                        zorder=2,
                    )
                    mean_x, mean_y = data.between[(i, j)]
                    ax.scatter(
                        mean_x,
                        mean_y,
                        s=16,
                        color=accent,
                        edgecolor=theme_in_use.background,
                        linewidth=0.4,
                        zorder=3,
                    )
                    ax.set_xlim(*lims[j])
                    ax.set_ylim(*lims[i])
                else:  # the three correlations of the pair
                    ax.set_axis_off()
                    for line, (kind, colour) in enumerate(
                        (
                            ("overall", theme_in_use.ink),
                            ("between", accent),
                            ("within", theme_in_use.muted),
                        )
                    ):
                        r = data.corr[kind][i, j]
                        ax.text(
                            0.5,
                            0.78 - 0.28 * line,
                            label(
                                f"viz.label.pp_{kind}",
                                canvas.lang,
                                r="-" if np.isnan(r) else f"{r:.2f}",
                            ),
                            transform=ax.transAxes,
                            ha="center",
                            va="center",
                            fontsize="small",
                            color=colour,
                        )
                if i < k - 1:
                    ax.tick_params(labelbottom=False)
                if j > 0 or i == 0:
                    ax.tick_params(labelleft=False)
                ax.tick_params(labelsize="x-small")
        for j in range(k):
            grid[k - 1][j].set_xlabel(data.names[j], fontsize="small")
        for i in range(1, k):
            grid[i][0].set_ylabel(data.names[i], fontsize="small")
        grid[0][0].set_ylabel(data.names[0], fontsize="small")
        note = label("viz.label.pp_note", canvas.lang)
        if data.sampled:
            note += label("viz.label.pp_sampled", canvas.lang, drawn=MAX_POINTS, n=data.n_obs)
        fig.supxlabel(note, x=1.0, ha="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label("viz.label.pp_title", canvas.lang, k=k)
        return fig


__all__ = ["pairplot"]
