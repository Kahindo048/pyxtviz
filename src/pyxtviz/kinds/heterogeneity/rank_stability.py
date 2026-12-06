"""``rank_stability``: do the units keep their rank from one period to another.

A map of the Spearman rank correlation between every two periods (each cell: the correlation of the
order of the units in the two periods, over the units observed in both).  A map that is bright
everywhere says the order of the units hardly changes; one that fades away from the diagonal says
the order drifts, the farther apart the periods the less alike.  The correlation between each
period and the next one is written along the diagonal.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.rank_stability import rank_stability as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.rs_bar": {
            "en": "Rank correlation (Spearman)",
            "fr": "Corrélation de rangs (Spearman)",
        },
        "viz.label.rs_note": {
            "en": "mean correlation between consecutive periods {mean:.2f}; {shown} of {n} periods",
            "fr": "corrélation moyenne entre périodes consécutives {mean:.2f} ; {shown} périodes "
            "sur {n}",
        },
        "viz.label.rs_title": {
            "en": "Stability of the rank of the units by {name}",
            "fr": "Stabilité du rang des unités selon {name}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "Are the ranks of the units stable from one period to the next (rank correlation)?",
        "fr": "Les rangs des unités sont-ils stables d'une période à l'autre (corrélation de "
        "rangs) ?",
    },
    summary="The Spearman correlation of the order of the units between every two periods.",
    wave=3,
    gallery=(
        GalleryExample(
            "rank_stability",
            "The rank correlation of the countries' output between every two years.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("rank_stability", SPEC)
def rank_stability(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the rank correlation of the units between every two periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette (a diverging one centres on 0, e.g. ``"blue_vermilion"``), the colours of
        the correlations.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If fewer than 2 periods have enough units.
    """
    import matplotlib

    with open_canvas(
        "rank_stability",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.positions.size
        if ax is None and figsize is None:
            side = max(theme_in_use.panel_height, 2.0 + 0.28 * k)
            # the axes are square and the note under them wraps onto more lines in a large font:
            # a little more height keeps the title in the picture (slides, 16 pt: +0.4 inch)
            extra = max(0.0, 0.06 * (matplotlib.rcParams["font.size"] - 9.0))
            cast("Figure", canvas.fig).set_size_inches(side + 1.6, side + extra)
        image = axes.imshow(
            np.ma.masked_invalid(data.rho),
            cmap=canvas.diverging_cmap,
            vmin=-1.0,
            vmax=1.0,
            interpolation="nearest",
            aspect="equal",
        )
        axes.grid(False)
        names = calendar.labels(data.positions)
        axes.set_xticks(range(k), names, rotation=90, fontsize="x-small" if k > 8 else None)
        axes.set_yticks(range(k), names, fontsize="x-small" if k > 8 else None)
        if k <= 12:
            for a in range(k):
                for b in range(k):
                    if np.isfinite(data.rho[a, b]) and abs(a - b) <= 1:
                        axes.text(
                            b,
                            a,
                            f"{data.rho[a, b]:.2f}",
                            ha="center",
                            va="center",
                            fontsize="x-small",
                            color=theme_in_use.ink,
                        )
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.8, pad=0.03, fraction=0.05)
        bar.set_label(label("viz.label.rs_bar", canvas.lang))
        bar.outline.set_visible(False)
        wrap_to_axes(
            axes.text(
                0.5,
                -0.2 if k > 8 else -0.12,
                label(
                    "viz.label.rs_note",
                    canvas.lang,
                    mean=data.mean_consecutive,
                    shown=k,
                    n=data.n_periods,
                ),
                transform=axes.transAxes,
                ha="center",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            axes,
        )
        canvas.default_title = label("viz.label.rs_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["rank_stability"]
