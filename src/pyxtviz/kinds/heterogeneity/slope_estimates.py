"""``slope_estimates``: do the slopes of the units differ from the common slope.

A forest plot: one row per unit (sorted by slope), a dot at its slope of ``y`` on ``x`` and a bar
for its interval; the vertical line is the common slope of the panel (the within slope).  A unit
whose bar does not reach the line is in the second colour: its slope is far from the common one
given how well it is estimated.  This is a description of the units, not a test of equal slopes
(the intervals are those of each unit alone, uncorrected for the number of units compared).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.slope_estimates import DEFAULT_SAMPLE
from pyxtviz.data.heterogeneity.slope_estimates import slope_estimates as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: The most unit names written at the side before only the highlighted ones are.
_NAMED_UP_TO = 40

register_messages(
    "viz",
    {
        "viz.label.sest_x": {"en": "Slope of {y} on {x}", "fr": "Pente de {y} sur {x}"},
        "viz.label.sest_note": {
            "en": "line: common (within) slope {common:.3g}; coloured: interval of {level:.0f} % "
            "without it ({n} of {total} units)",
            "fr": "trait : pente commune (intra) {common:.3g} ; en couleur : intervalle à "
            "{level:.0f} % qui ne la contient pas ({n} unités sur {total})",
        },
        "viz.label.sest_title": {
            "en": "Slope of {y} on {x} in each unit",
            "fr": "Pente de {y} sur {x} dans chaque unité",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "Do the slopes of the units differ from the common slope (descriptive)?",
        "fr": "Les pentes unitaires diffèrent-elles de la pente commune (descriptif, ce n'est "
        "pas un test) ?",
    },
    summary="The slope of each unit with its interval, and the common slope of the panel.",
    wave=3,
    gallery=(
        GalleryExample(
            "slope_estimates",
            "The slope of growth on income in 40 countries, with the common slope as a line.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("slope_heterogeneity",),
)


@register_kind("slope_estimates", SPEC)
def slope_estimates(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    level: float = 0.95,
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
    """Draw the slope of ``y`` on ``x`` of each unit with its interval.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 40).
    seed
        Seed of the random draw.
    highlight
        Labels of units whose name is drawn in bold (at most three).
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
        Name of a palette, a list of colours or a ``Palette``; the first two colours are the units
        that agree with the common slope and the ones that do not.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note explains the colours.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the slopes are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``level`` is not strictly between 0 and 1, or fewer than 3
        units have a slope.
    """
    import matplotlib

    with open_canvas(
        "slope_estimates",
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
            cast("str", x),
            cast("str", y),
            level=level,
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
        k = data.labels.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.4 + 0.2 * min(k, 80))
            )
        base = matplotlib.rcParams["lines.linewidth"]
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        rows = np.arange(k)
        differs = data.differs
        colours = [second if d else first for d in differs]
        axes.axvline(data.common, color=theme_in_use.ink, linewidth=1.1 * base, zorder=2)
        axes.hlines(rows, data.low, data.high, colors=colours, linewidth=1.3 * base, zorder=3)
        axes.scatter(
            data.slope,
            rows,
            s=26,
            c=colours,
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=4,
        )
        axes.set_ylim(k - 0.5, -0.5)
        bold = {int(code) for code in data.selection.highlight.tolist()}
        labels = [str(u) for u in data.labels.tolist()]
        shown = (
            [int(r) for r in rows]
            if k <= _NAMED_UP_TO
            else [i for i, c in enumerate(data.codes.tolist()) if c in bold]
        )
        axes.set_yticks(shown, [labels[i] for i in shown], fontsize="x-small" if k > 24 else None)
        for tick, row in zip(axes.get_yticklabels(), shown, strict=True):
            if int(data.codes[row]) in bold:
                tick.set_fontweight("bold")
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(label("viz.label.sest_x", canvas.lang, y=data.y_name, x=data.x_name))
        axes.annotate(
            label(
                "viz.label.sest_note",
                canvas.lang,
                common=data.common,
                level=100 * data.level,
                n=data.n_differ,
                total=data.n_estimated,
            ),
            (1.0, 0.0),
            xycoords="axes fraction",
            xytext=(0, -34),
            textcoords="offset points",
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sample_text:
            axes.set_title(sample_text, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.sest_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        return axes


__all__ = ["slope_estimates"]
