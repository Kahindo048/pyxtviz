"""``boxplot_by_unit``: which units stand apart, and how spread out is each one.

One horizontal box per unit, in order of its median (the highest at the top): the box runs from the
first to the third quartile of the unit's own values, the bar inside is its median, the whiskers
reach the most extreme values within 1.5 interquartile ranges, and the dots are the values beyond.
The dotted line is the median of all the observations, to see who is above and who is below.  With
many units the figure draws a reproducible sample (30 by default), like ``lines``; name units with
``highlight`` to colour them.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.boxplot_by_unit import DEFAULT_SAMPLE
from pyxtviz.data.distributions.boxplot_by_unit import boxplot_by_unit as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.bu_title": {
            "en": "{name} within each unit",
            "fr": "{name} au sein de chaque unité",
        },
        "viz.label.bu_pooled": {
            "en": "median of all observations",
            "fr": "médiane de toutes les observations",
        },
        "viz.label.bu_units": {"en": "Units", "fr": "Unités"},
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "Which units stand apart from the others, and how spread out is each one?",
        "fr": "Quelles unités s'écartent des autres, et quelle est la dispersion dans chacune ?",
    },
    summary="A box plot of the values of each unit, in order of median.",
    wave=1,
    gallery=(
        GalleryExample(
            "boxplot_by_unit",
            "The spread of growth inside each of 20 units, the highest median at the top; two "
            "units named in colour.",
            ("growth",),
            {"sample": 20, "highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)

#: With more units than this, the names at the side of the boxes are written smaller.
_NAMED_SMALL = 24


@register_kind("boxplot_by_unit", SPEC)
def boxplot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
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
        Accepted for uniformity; the dotted line is named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the boxes are drawn on.
    """
    with open_canvas(
        "boxplot_by_unit",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(
            panel,
            variable,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.order.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.3 + 0.2 * k)
            )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        face = [
            colours[(1 + marked[int(code)]) % len(colours)] if int(code) in marked else colours[0]
            for code in data.order
        ]
        rows = np.arange(k)
        axes.hlines(
            rows, data.whisker_low, data.q1, color=theme_in_use.muted, linewidth=0.9, zorder=2
        )
        axes.hlines(
            rows, data.q3, data.whisker_high, color=theme_in_use.muted, linewidth=0.9, zorder=2
        )
        axes.barh(
            rows,
            data.q3 - data.q1,
            left=data.q1,
            height=0.62,
            color=face,
            alpha=0.6,
            edgecolor=face,
            linewidth=0.9,
            zorder=3,
        )
        axes.vlines(
            data.median, rows - 0.31, rows + 0.31, color=theme_in_use.ink, linewidth=1.6, zorder=4
        )
        if data.outlier_row.size:
            axes.scatter(
                data.outlier_value,
                data.outlier_row,
                s=9,
                color=theme_in_use.muted,
                zorder=3,
            )
        axes.axvline(
            data.pooled_median, color=theme_in_use.ink, linewidth=0.8, linestyle=":", zorder=1
        )
        axes.set_yticks(
            rows,
            [str(unit) for unit in data.labels],
            fontsize="x-small" if k > _NAMED_SMALL else None,
        )
        axes.set_ylim(k - 0.5, -1.3)  # highest median on top, a free row above for the note
        axes.text(
            data.pooled_median,
            -0.95,
            label("viz.label.bu_pooled", canvas.lang),
            ha="center",
            va="center",
            fontsize="small",
            color=theme_in_use.muted,
        )
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(data.variable)
        axes.set_ylabel(label("viz.label.bu_units", canvas.lang))
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            axes.set_title(note, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label("viz.label.bu_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["boxplot_by_unit"]
