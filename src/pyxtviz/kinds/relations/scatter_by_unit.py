"""``scatter_by_unit``: is the relation of y to x the same inside each unit.

The points of each unit of a sample, with the least-squares line of each unit: if the relation were
the same everywhere the lines would be parallel and close.  Grey lines are the units, the dashed
line is the pooled regression of all the observations, and the dotted one has the within slope (the
one a fixed-effects estimator uses) through the means of the data.  Units named in ``highlight`` are
drawn in colour with their name at the end of the line.  A line rests on a handful of points: read
the spread of the lines as a description, not as an estimate.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.scatter_by_unit import DEFAULT_SAMPLE
from pyxtviz.data.relations.scatter_by_unit import scatter_by_unit as compute
from pyxtviz.draw.points import point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes

register_messages(
    "viz",
    {
        "viz.label.sbu_pooled": {
            "en": "pooled slope {slope:.2f}",
            "fr": "pente globale {slope:.2f}",
        },
        "viz.label.sbu_within": {
            "en": "within slope {slope:.2f}",
            "fr": "pente within {slope:.2f}",
        },
        "viz.label.sbu_title": {
            "en": "{y} on {x}, unit by unit",
            "fr": "{y} selon {x}, unité par unité",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "Is the relation of y to x the same in each unit?",
        "fr": "La relation x-y est-elle la même pour chaque unité (nuage coloré, droite par "
        "unité) ?",
    },
    summary="The points and the regression line of each unit of a sample, with pooled and "
    "within slopes.",
    wave=1,
    gallery=(
        GalleryExample(
            "scatter_by_unit",
            "The line of growth on income inside each of 12 units; two units named in colour.",
            ("income", "growth"),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("scatter_by_unit", SPEC)
def scatter_by_unit(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the points and the regression line of ``y`` on ``x`` for each unit of a sample.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and the vertical axis (columns or Stata-style
        terms).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean of ``y``) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 12).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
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
        Accepted for uniformity; the note under the axes names the lines.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the points and lines are drawn on.
    """
    with open_canvas(
        "scatter_by_unit",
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
            x,
            y,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        every = np.concatenate([u.x for u in data.units]) if data.units else np.empty(0)
        style = point_style(int(every.size))
        for fit in data.units:
            if fit.x.size == 0:
                continue
            colour = (
                canvas.colors[(1 + marked[fit.code]) % len(canvas.colors)]
                if fit.code in marked
                else theme_in_use.grey
            )
            hot = fit.code in marked
            axes.scatter(
                fit.x,
                fit.y,
                s=style.size if hot else 0.6 * style.size,
                color=colour,
                alpha=0.9 if hot else min(style.alpha, 0.5),
                linewidth=0,
                rasterized=style.rasterized,
                zorder=4 if hot else 2,
            )
            if np.isfinite(fit.slope):
                ends = np.array([np.min(fit.x), np.max(fit.x)])
                axes.plot(
                    ends,
                    fit.intercept + fit.slope * ends,
                    color=colour,
                    linewidth=1.5 if hot else 0.8,
                    alpha=1.0 if hot else 0.7,
                    zorder=5 if hot else 3,
                )
                if hot:
                    axes.annotate(
                        str(fit.label),
                        (ends[1], fit.intercept + fit.slope * ends[1]),
                        xytext=(4, 0),
                        textcoords="offset points",
                        va="center",
                        fontsize="small",
                        color=colour,
                    )
        low, high = axes.get_xlim()
        reach = np.array([low, high])
        axes.plot(
            reach,
            data.pooled_intercept + data.pooled_slope * reach,
            color=theme_in_use.ink,
            linewidth=1.0,
            linestyle="--",
            zorder=6,
        )
        if np.isfinite(data.within_slope) and every.size:
            centre_x, centre_y = (
                float(np.mean(every)),
                float(np.mean(np.concatenate([u.y for u in data.units]))),
            )
            axes.plot(
                reach,
                centre_y + data.within_slope * (reach - centre_x),
                color=theme_in_use.ink,
                linewidth=1.0,
                linestyle=":",
                zorder=6,
            )
        axes.set_xlim(low, high)
        axes.set_xlabel(data.x_name)
        axes.set_ylabel(data.y_name)
        notes = [
            label("viz.label.sbu_pooled", canvas.lang, slope=data.pooled_slope),
            label("viz.label.sbu_within", canvas.lang, slope=data.within_slope),
        ]
        sampled = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        axes.text(
            0.99,
            -0.2,
            "; ".join([*notes, *([sampled] if sampled else [])]),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.sbu_title", canvas.lang, x=data.x_name, y=data.y_name
        )
        return axes


__all__ = ["scatter_by_unit"]
