"""``t_distribution``: how many periods is each unit observed, and how far from balanced.

One bar for each number of periods in which units are observed, with the balanced case (every unit
observed in every period) marked.  It answers the question that comes before any estimator on an
unbalanced panel: is it nearly balanced, or are there many short units?  The measures of
imbalance are those of Ahrens and Pincus (1981), as in ``plm::punbalancedness``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.t_distribution import t_distribution as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.tdist_x": {
            "en": "Periods in which the unit is observed",
            "fr": "Périodes où l'unité est observée",
        },
        "viz.label.tdist_y": {"en": "Number of units", "fr": "Nombre d'unités"},
        "viz.label.tdist_full": {
            "en": "balanced: all {n} periods",
            "fr": "cylindré : les {n} périodes",
        },
        "viz.label.tdist_mean": {"en": "mean {mean:.1f}", "fr": "moyenne {mean:.1f}"},
        "viz.label.tdist_measures": {
            "en": "gamma {gamma:.2f}, nu {nu:.2f}: {fill:.0f} % of the cells observed",
            "fr": "gamma {gamma:.2f}, nu {nu:.2f} : {fill:.0f} % des cellules observées",
        },
        "viz.label.tdist_title": {
            "en": "{n} units, observed in {low} to {high} of {periods} periods",
            "fr": "{n} unités, observées sur {low} à {high} des {periods} périodes",
        },
        "viz.label.tdist_balanced": {
            "en": "Balanced panel: all {n} units are observed in all {periods} periods",
            "fr": "Panel cylindré : les {n} unités sont observées aux {periods} périodes",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "How many periods is each unit observed, and how far is the panel from balanced?",
        "fr": "Combien de périodes observe-t-on par unité, et à quelle distance du cylindré ?",
    },
    summary="Number of units by number of periods observed, with the measures of imbalance.",
    wave=1,
    gallery=(
        GalleryExample(
            "t_distribution",
            "How many periods each unit is observed, against the full calendar.",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("xtdescribe", "unbalancedness"),
)


@register_kind("t_distribution", SPEC)
def t_distribution(
    panel: ExtendedPanelLike,
    *,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the number of units for each number of periods in which they are observed.

    Parameters
    ----------
    panel
        The declared panel.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the marks are named on the figure and need no legend.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the bars are drawn on.
    """
    with open_canvas(
        "t_distribution",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        wide = data.n_periods > 40  # many periods: bars side by side, without gaps
        axes.bar(
            data.observed,
            data.units,
            width=1.0 if wide else 0.7,
            color=canvas.colors[0],
            zorder=3,
        )
        # the upper third of the panel is left free for the three notes, so no bar is under a text
        axes.set_ylim(0, float(np.max(data.units)) * 1.5)
        axes.set_xlim(max(0.2, data.t_min - 1.5), data.n_periods + 0.8)
        marks: list[tuple[float, str, str, str, str, float]] = [
            (float(data.n_periods), "--", theme_in_use.ink, "right", "viz.label.tdist_full", 0.97),
        ]
        if not data.balanced:  # the mean is the balanced case when the panel is balanced
            marks.append(
                (data.t_mean, ":", theme_in_use.muted, "left", "viz.label.tdist_mean", 0.89)
            )
        for x, style, colour, align, key, height in marks:
            axes.axvline(x, color=colour, linewidth=0.9, linestyle=style, zorder=4)
            axes.text(
                x + (-0.3 if align == "right" else 0.3),
                height,
                label(key, canvas.lang, n=data.n_periods, mean=data.t_mean),
                transform=axes.get_xaxis_transform(),  # data on x, axes fraction on y
                ha=align,
                va="top",
                fontsize="small",
                color=colour,
            )
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.yaxis.set_major_locator(MaxNLocator(integer=True))
        axes.grid(axis="x", visible=False)
        axes.set_xlabel(label("viz.label.tdist_x", canvas.lang))
        axes.set_ylabel(label("viz.label.tdist_y", canvas.lang))
        axes.text(
            0.01,
            0.81,
            label(
                "viz.label.tdist_measures",
                canvas.lang,
                gamma=data.gamma,
                nu=data.nu,
                fill=100.0 * data.fill_rate,
            ),
            transform=axes.transAxes,
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = (
            label(
                "viz.label.tdist_balanced",
                canvas.lang,
                n=data.n_units,
                periods=data.n_periods,
            )
            if data.balanced
            else label(
                "viz.label.tdist_title",
                canvas.lang,
                n=data.n_units,
                low=data.t_min,
                high=data.t_max,
                periods=data.n_periods,
            )
        )
        return axes


__all__ = ["t_distribution"]
