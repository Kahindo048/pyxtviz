"""``violin_by_period``: how does the distribution of a variable change, period after period.

One violin per period: the width is the estimated density of the values of that period (all
violins on one scale, so a spread that widens or a bump that moves shows), the thick bar is the
interquartile range and the dot the median.  Where a period has too few or identical values there
is no density, only its median.  Compare with ``seaborn.violinplot``, which draws one violin per
category: here the categories are the periods of the calendar, on its time axis.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.violin_by_period import MAX_KDE
from pyxtviz.data.distributions.violin_by_period import violin_by_period as compute
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.vp_title": {
            "en": "{name}: distribution in each period",
            "fr": "{name} : distribution à chaque période",
        },
        "viz.label.vp_note": {
            "en": "width: density; bar: quartiles; dot: median",
            "fr": "largeur : densité ; barre : quartiles ; point : médiane",
        },
        "viz.label.vp_sampled": {
            "en": "; density from {n} values per period at most",
            "fr": " ; densité estimée sur {n} valeurs par période au plus",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "How does the distribution of a variable change, period after period?",
        "fr": "Comment la distribution d'une variable évolue-t-elle, période après période ?",
    },
    summary="A violin of the values of the variable in each period, with its quartiles.",
    wave=1,
    gallery=(
        GalleryExample(
            "violin_by_period",
            "The distribution of the growth rate in each year: width, quartiles and median.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("violin_by_period", SPEC)
def violin_by_period(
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
    """Draw the distribution of a variable in each period as a violin.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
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
        Accepted for uniformity; the note under the axes says how to read the violins.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the violins are drawn on.
    """
    with open_canvas(
        "violin_by_period",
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
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        x = time_axis_values(calendar, data.positions)
        spacing = float(np.min(np.diff(x))) if x.size > 1 else 1.0
        peak = float(np.nanmax(data.density)) if np.isfinite(data.density).any() else 1.0
        half = (
            0.46 * spacing * data.density / peak
        )  # the widest violin nearly touches its neighbours
        for i in range(x.size):
            shape = half[i]
            if np.isfinite(shape).any():
                axes.fill_betweenx(
                    data.grid,
                    x[i] - shape,
                    x[i] + shape,
                    where=np.isfinite(shape),
                    color=canvas.colors[0],
                    alpha=0.5,
                    linewidth=0.6,
                    edgecolor=canvas.colors[0],
                    zorder=2,
                )
        axes.vlines(x, data.q1, data.q3, color=theme_in_use.ink, linewidth=2.4, zorder=4)
        axes.scatter(
            x,
            data.median,
            s=14,
            color=theme_in_use.background,
            edgecolor=theme_in_use.ink,
            linewidth=0.8,
            zorder=5,
        )
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(data.variable)
        format_time_axis(axes, calendar)
        note = label("viz.label.vp_note", canvas.lang)
        if int(np.max(data.n_obs)) > MAX_KDE:
            note += label("viz.label.vp_sampled", canvas.lang, n=MAX_KDE)
        axes.text(
            0.99,
            -0.2,
            note,
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.vp_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["violin_by_period"]
