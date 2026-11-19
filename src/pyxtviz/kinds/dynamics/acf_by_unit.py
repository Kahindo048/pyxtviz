"""``acf_by_unit``: how much a variable remembers its past, overall and unit by unit.

The bars are the autocorrelation of the deviations from the unit mean at each lag, over all the
units together; the thin lines are the autocorrelation of each of a sample of units on its own, so
that a unit that behaves differently from the rest stands out.  The grey band is the band of a zero
autocorrelation: bars inside it are indistinguishable from none.  A slowly decaying series of
positive bars is persistence; alternating signs are oscillation.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.acf_by_unit import DEFAULT_SAMPLE
from pyxtviz.data.dynamics.acf_by_unit import acf_by_unit as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.acf_x": {"en": "Lag (periods)", "fr": "Décalage (périodes)"},
        "viz.label.acf_y": {"en": "Autocorrelation", "fr": "Autocorrélation"},
        "viz.label.acf_note": {
            "en": "bars: all units together; lines: each unit alone; grey band: zero "
            "autocorrelation (±1.96 / sqrt(n))",
            "fr": "barres : toutes les unités ensemble ; traits : chaque unité seule ; bande "
            "grise : autocorrélation nulle (±1,96 / sqrt(n))",
        },
        "viz.label.acf_title": {
            "en": "Autocorrelation of {name} within units",
            "fr": "Autocorrélation de {name} au sein des unités",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "What is the autocorrelation of a variable, overall and unit by unit?",
        "fr": "Quelle est l'autocorrélation d'une variable, globale et unité par unité ?",
    },
    summary="Autocorrelation of the deviations from the unit mean, overall and for each unit.",
    wave=2,
    gallery=(
        GalleryExample(
            "acf_by_unit",
            "The autocorrelation of output, overall and in each of 30 countries.",
            ("output",),
            {"max_lag": 6},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("autocorr",),
)


@register_kind("acf_by_unit", SPEC)
def acf_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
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
    """Draw the autocorrelation of a variable, overall and for each of some units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    max_lag
        Largest lag, from 1 to 40 (default 8).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units drawn (default 30).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in colour (at most three).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the bars and the lines.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the autocorrelations are drawn on.

    Raises
    ------
    VizError
        If ``max_lag`` is not from 1 to 40 or no pair of rows can be formed.
    """
    import matplotlib

    with open_canvas(
        "acf_by_unit",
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
            max_lag=max_lag,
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
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        lags = data.lags.astype(float)
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        axes.fill_between(
            lags,
            -data.band,
            data.band,
            step="mid",
            color=theme_in_use.grey,
            alpha=0.35,
            linewidth=0,
            zorder=1.5,
        )
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
        for row, code in enumerate(data.selection.codes.tolist()):
            if code in marked:
                continue
            axes.plot(
                lags,
                data.by_unit[row],
                color=theme_in_use.muted,
                linewidth=0.6 * base,
                alpha=0.5,
                zorder=3,
            )
        axes.bar(lags, np.nan_to_num(data.overall), width=0.5, color=colours[0], zorder=4)
        for row, code in enumerate(data.selection.codes.tolist()):
            if code not in marked:
                continue
            colour = colours[(1 + marked[code]) % len(colours)]
            axes.plot(
                lags,
                data.by_unit[row],
                color=colour,
                linewidth=1.3 * base,
                marker="o",
                markersize=3,
                zorder=5,
            )
            seen = np.flatnonzero(np.isfinite(data.by_unit[row]))
            if seen.size:
                axes.annotate(
                    str(data.labels[row]),
                    (lags[seen[-1]], data.by_unit[row][seen[-1]]),
                    xytext=(4, 0),
                    textcoords="offset points",
                    fontsize="small",
                    color=colour,
                    va="center",
                )
        axes.set_xticks(lags)
        axes.set_ylim(-1.05, 1.05)
        axes.set_xlabel(label("viz.label.acf_x", canvas.lang))
        axes.set_ylabel(label("viz.label.acf_y", canvas.lang))
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sample_text:
            axes.set_title(sample_text, loc="right", fontsize="small", color=theme_in_use.muted)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.acf_note", canvas.lang),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.acf_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["acf_by_unit"]
