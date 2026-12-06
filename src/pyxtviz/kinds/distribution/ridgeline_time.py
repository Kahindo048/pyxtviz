"""``ridgeline_time``: how the distribution of a variable changes, period after period.

One density per period, drawn as overlapping ridges from the earliest period at the top to the
latest at the bottom, all on the same horizontal scale and the same height scale.  A tick marks the
median of each period.  A ridge that moves right is a period of higher values; one that widens is a
period where the units drift apart; two humps are two kinds of units.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.ridgeline_time import ridgeline_time as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: Height of the highest ridge, in the distance between two ridges.
_OVERLAP = 2.2

register_messages(
    "viz",
    {
        "viz.label.rt_note": {
            "en": "{shown} of {n} periods drawn; tick: median; smoothing {h:.2g}",
            "fr": "{shown} périodes sur {n} dessinées ; trait : médiane ; lissage {h:.2g}",
        },
        "viz.label.rt_sparse": {
            "en": " {n} periods with too few values are left out.",
            "fr": " {n} périodes ayant trop peu de valeurs sont écartées.",
        },
        "viz.label.rt_title": {
            "en": "{name}: distribution by period",
            "fr": "{name} : distribution par période",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "How does the distribution change over time (overlapping ridges)?",
        "fr": "Comment la distribution se déforme-t-elle au fil du temps (crêtes superposées) ?",
    },
    summary="One density per period, as overlapping ridges from the earliest to the latest.",
    wave=2,
    gallery=(
        GalleryExample(
            "ridgeline_time",
            "The distribution of growth in each year, the earliest at the top.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("ridgeline_time", SPEC)
def ridgeline_time(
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
    """Draw the density of a variable in each period as overlapping ridges.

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
        Name of a palette, a list of colours or a ``Palette``; its first colour fills the ridges.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the periods are named on the left.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the ridges are drawn on.

    Raises
    ------
    VizError
        If no period has enough values for a density.
    """
    with open_canvas(
        "ridgeline_time",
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
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.6 + 0.3 * k)
            )
        scale = _OVERLAP / float(np.max(data.density))
        colour = canvas.colors[0]
        for i in range(k):
            base = -float(i)  # the earliest period on top, drawn first so later ridges cover it
            top = base + scale * data.density[i]
            axes.fill_between(
                data.grid, base, top, color=colour, alpha=1.0, linewidth=0, zorder=2 + i * 0.01
            )
            axes.plot(
                data.grid, top, color=theme_in_use.background, linewidth=1.6, zorder=2.5 + i * 0.01
            )
            axes.plot(data.grid, top, color=theme_in_use.ink, linewidth=0.7, zorder=2.6 + i * 0.01)
            axes.plot(
                [data.median[i]] * 2,
                [base, base + 0.35],
                color=theme_in_use.background,
                linewidth=1.2,
                zorder=2.7 + i * 0.01,
            )
        axes.set_yticks(-np.arange(k, dtype=float), calendar.labels(data.positions))
        axes.set_ylim(-(k - 1) - 0.3, _OVERLAP + 0.3)
        axes.grid(axis="y", visible=False)
        axes.set_xlim(float(data.grid[0]), float(data.grid[-1]))
        axes.set_xlabel(data.variable)
        axes.set_ylabel(panel.time_name)
        note = label("viz.label.rt_note", canvas.lang, shown=k, n=data.n_periods, h=data.bandwidth)
        if data.n_sparse:
            note += label("viz.label.rt_sparse", canvas.lang, n=data.n_sparse)
        axes.text(
            0.99,
            -0.14,
            note,
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.rt_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["ridgeline_time"]
