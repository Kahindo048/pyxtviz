"""``spaghetti``: what do all the units do, with a few of them in front and the median band.

The trajectory of every unit in light grey (a reproducible sample of 500 when there are more), so
that the shape of the whole panel shows, with the median of the units in each period and the band
between the first and the third quartile drawn over them.  Units named in ``highlight`` are drawn in
colour with their name at the end of the line.  Unlike ``lines``, which draws a dozen units and the
mean, this figure is for seeing many units at once; the band is computed on all the units, whatever
is drawn.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.collections import LineCollection
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.spaghetti import DEFAULT_SAMPLE
from pyxtviz.data.dynamics.spaghetti import spaghetti as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.draw.bands import draw_line_with_band
from pyxtviz.draw.labels import end_label, start_label
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.sp_median": {
            "en": "median and quartiles of all units",
            "fr": "médiane et quartiles de toutes les unités",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "What do all the units do, with a few in front and a median band?",
        "fr": "Que font toutes les unités, avec quelques unités mises en avant et une bande "
        "médiane ?",
    },
    summary="Every unit's trajectory in grey, the median band over them, some units in colour.",
    wave=1,
    gallery=(
        GalleryExample(
            "spaghetti",
            "Every country's growth in grey, the median and quartiles by year, and two countries "
            "named in colour.",
            ("growth",),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("group_mean",),
)


@register_kind("spaghetti", SPEC)
def spaghetti(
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
    """Draw the trajectory of every unit, the median band and some units in colour.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of all of them, or one of ``"top"``, ``"bottom"``
        (highest and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 500).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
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
        Accepted for uniformity; the band is named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the trajectories are drawn on.
    """
    import matplotlib

    with open_canvas(
        "spaghetti",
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
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        grey: list[np.ndarray] = []
        for line in data.lines:
            positions, values = line.broken()
            x = time_axis_values(calendar, positions)
            if line.code in marked:
                colour = canvas.colors[(1 + marked[line.code]) % len(canvas.colors)]
                axes.plot(x, values, color=colour, linewidth=0.95 * base, zorder=4)
                end_label(axes, x, values, str(line.label), color=colour)
            elif x.size:
                grey.append(np.column_stack([x, values]))
        if grey:
            axes.add_collection(
                LineCollection(
                    grey,
                    colors=theme_in_use.grey,
                    linewidths=0.5 * base,
                    alpha=0.4 if len(grey) < 200 else 0.25,
                    zorder=2,
                    rasterized=len(grey) > 100,
                )
            )
            axes.autoscale_view()
        x_band = time_axis_values(calendar, data.positions)
        draw_line_with_band(
            axes,
            x_band,
            data.median,
            data.q1,
            data.q3,
            color=theme_in_use.ink,
            linewidth=1.05 * base,
            alpha=0.16,
            zorder=3,
        )
        start_label(
            axes,
            x_band,
            data.median,
            label("viz.label.sp_median", canvas.lang),
            color=theme_in_use.ink,
            bbox={
                "facecolor": theme_in_use.background,
                "edgecolor": "none",
                "alpha": 0.8,
                "pad": 1.5,
            },
            zorder=5,
        )
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(data.variable)
        format_time_axis(axes, calendar)
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            corner_note(axes, note, color=theme_in_use.muted)
        return axes


__all__ = ["spaghetti"]
