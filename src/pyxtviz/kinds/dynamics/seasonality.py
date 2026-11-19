"""``seasonality``: the sub-series of a variable by month, quarter or position in a cycle.

One small panel per phase of the cycle (a month, a quarter), all on the same vertical scale: in
each, the average over the units of the variable in that phase, cycle after cycle (year after
year); the dashed line is the average of the phase over all the cycles.  Dashed lines at different
heights are a seasonal pattern; a line that drifts away from its dashed average is a pattern that
changes.  The values are deviations from the mean of their unit, so that the level of the units
does not hide the cycle (``within=False`` keeps the raw values).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.seasonality import seasonality as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.seas_cycle": {"en": "cycle", "fr": "cycle"},
        "viz.label.seas_amplitude": {
            "en": "dashed: mean of the phase; amplitude between phases {amplitude:.3g}",
            "fr": "tirets : moyenne de la phase ; amplitude entre phases {amplitude:.3g}",
        },
        "viz.label.seas_title_within": {
            "en": "{name}: sub-series by phase (deviations from the unit mean)",
            "fr": "{name} : sous-séries par phase (écarts à la moyenne de l'unité)",
        },
        "viz.label.seas_title": {
            "en": "{name}: sub-series by phase",
            "fr": "{name} : sous-séries par phase",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="figure",
    question={
        "en": "Is there seasonality (sub-series by month or quarter)?",
        "fr": "Y a-t-il une saisonnalité (sous-séries par mois ou trimestre) ?",
    },
    summary="One panel per month, quarter or phase: the mean of the units, cycle after cycle.",
    wave=3,
    gallery=(
        GalleryExample(
            "seasonality",
            "Growth cut in cycles of four years (the gallery years are not months): one panel per "
            "year of the cycle.",
            ("growth",),
            {"season": 4},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("seasonal",),
)


@register_kind("seasonality", SPEC)
def seasonality(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    season: int | None = None,
    within: bool = True,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the sub-series of a variable by phase of a cycle.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    season
        Periods in a cycle, from 2 to 12; inferred for a monthly (12) or quarterly (4) calendar and
        required otherwise.
    within
        Take the deviations from the unit mean first (default ``True``).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the sub-series.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the dashed lines.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``season`` is not from 2 to 12, cannot be inferred, or the window is shorter than a
        cycle.
    """
    with open_canvas(
        "seasonality",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, season=season, within=within, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        rows, columns = grid_shape(data.season, max_columns=4)
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.5 * rows + 0.9)
            )
        axes = np.atleast_1d(
            fig.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)
        ).ravel()
        colour = canvas.colors[0]
        x = np.arange(data.cycles.size)
        for phase in range(data.season):
            ax = axes[phase]
            ax.plot(
                x, data.mean[phase], color=colour, linewidth=1.2, marker="o", markersize=3, zorder=3
            )
            if np.isfinite(data.phase_mean[phase]):
                ax.axhline(
                    data.phase_mean[phase],
                    color=theme_in_use.ink,
                    linewidth=0.9,
                    linestyle="--",
                    zorder=2,
                )
            ax.axhline(
                0.0 if data.within else float(np.nanmean(data.phase_mean)),
                color=theme_in_use.grid,
                linewidth=0.7,
                zorder=1,
            )
            ax.set_title(data.phase_names[phase], fontsize="small")
        for ax in axes[data.season :]:
            ax.set_axis_off()
        ticks = np.arange(0, x.size, max(1, -(-x.size // 4)))
        for ax in axes[: data.season]:
            ax.set_xticks(ticks, [str(c) for c in data.cycles[ticks]], fontsize="x-small")
            ax.label_outer()
        fig.supxlabel(label("viz.label.seas_cycle", canvas.lang), fontsize="small")
        fig.text(
            0.99,
            0.005,
            label("viz.label.seas_amplitude", canvas.lang, amplitude=data.amplitude),
            ha="right",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.seas_title_within" if data.within else "viz.label.seas_title",
            canvas.lang,
            name=data.variable,
        )
        return fig


__all__ = ["seasonality"]
