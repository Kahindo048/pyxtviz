"""``within_scatter_binned``: the relation of two variables net of the units, as a binned scatter.

Both variables are taken as deviations from the mean of their unit (what a unit fixed effect
removes), the deviations of ``x`` are cut in groups of the same number of rows, and each group is a
dot: the mean of ``x`` and the mean of ``y`` in it, with the standard error of the latter.  The
line is the least-squares line through all the deviations.  It reads like a scatter plot but stays
light and readable for millions of rows.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.within_scatter_binned import BINS
from pyxtviz.data.relations.within_scatter_binned import within_scatter_binned as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.wsb_x": {
            "en": "{name}, deviation from the unit mean",
            "fr": "{name}, écart à la moyenne de l'unité",
        },
        "viz.label.wsb_y": {
            "en": "{name}, deviation from the unit mean",
            "fr": "{name}, écart à la moyenne de l'unité",
        },
        "viz.label.wsb_note": {
            "en": "{bins} groups of {size} rows; slope {slope:.3g}, correlation {r:.2f}",
            "fr": "{bins} groupes d'environ {size} lignes ; pente {slope:.3g}, corrélation {r:.2f}",
        },
        "viz.label.wsb_title": {
            "en": "{y} on {x} within units, binned",
            "fr": "{y} selon {x} au sein des unités, par groupes",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "What is the relation of x and y net of the unit effects (binned scatter)?",
        "fr": "Quelle est la relation x-y nette des effets d'unité (nuage binné) ?",
    },
    summary="Groups of the within deviations of x, with the mean of y in each, and the line.",
    wave=2,
    gallery=(
        GalleryExample(
            "within_scatter_binned",
            "Growth against income, both net of the mean of their country, in groups of rows.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("within",),
)


@register_kind("within_scatter_binned", SPEC)
def within_scatter_binned(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    bins: int = BINS,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the binned scatter plot of the within deviations of ``y`` on those of ``x``.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    bins
        Number of groups, from 2 to 200 (default 20).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the dots.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the groups are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``bins`` is not from 2 to 200, or too few rows can be used.
    """
    import matplotlib

    with open_canvas(
        "within_scatter_binned",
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
            panel, cast("str", x), cast("str", y), bins=bins, time=time, lang=canvas.lang
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        colour = canvas.colors[0]
        ends = np.array([np.min(data.x), np.max(data.x)])
        if np.isfinite(data.slope):
            axes.plot(
                ends,
                data.intercept + data.slope * ends,
                color=theme_in_use.ink,
                linewidth=0.8 * base,
                zorder=2,
            )
        known = np.isfinite(data.y_se)
        axes.vlines(
            data.x[known],
            (data.y - 1.96 * data.y_se)[known],
            (data.y + 1.96 * data.y_se)[known],
            color=colour,
            linewidth=1.0,
            alpha=0.6,
            zorder=3,
        )
        axes.scatter(
            data.x,
            data.y,
            s=34,
            color=colour,
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=4,
        )
        axes.set_xlabel(label("viz.label.wsb_x", canvas.lang, name=data.x_name))
        axes.set_ylabel(label("viz.label.wsb_y", canvas.lang, name=data.y_name))
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.wsb_note",
                canvas.lang,
                bins=data.n.size,
                size=int(round(data.n_obs / data.n.size)),
                slope=data.slope,
                r=data.correlation,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.wsb_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        return axes


__all__ = ["within_scatter_binned"]
