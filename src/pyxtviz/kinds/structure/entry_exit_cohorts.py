"""``entry_exit_cohorts``: when units enter and leave, and how each cohort of entry lasts.

Above, one row per cohort (the units that enter in the same period) and one column per period: the
colour is the share of the cohort that is observed then.  A row that fades to the right is a cohort
that loses units.  Below, the units that enter (up) and the units that leave (down) in each
period; the units already there in the first period are the initial ones and are not counted as
entries, and the ones still there in the last period have not left.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.entry_exit_cohorts import entry_exit_cohorts as compute
from pyxtviz.draw.heat import draw_heat
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.eec_cohort": {"en": "{period} ({n})", "fr": "{period} ({n})"},
        "viz.label.eec_y": {"en": "Cohort of entry (units)", "fr": "Cohorte d'entrée (unités)"},
        "viz.label.eec_bar": {
            "en": "share of the cohort observed",
            "fr": "part de la cohorte observée",
        },
        "viz.label.eec_enter": {"en": "enter", "fr": "entrent"},
        "viz.label.eec_leave": {"en": "leave", "fr": "sortent"},
        "viz.label.eec_units": {"en": "Units", "fr": "Unités"},
        "viz.label.eec_note": {
            "en": "{initial} of {n} units are there from the first period",
            "fr": "{initial} unités sur {n} sont là dès la première période",
        },
        "viz.label.eec_title": {
            "en": "Entry and exit of the units, by cohort",
            "fr": "Entrées et sorties des unités, par cohorte",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="figure",
    question={
        "en": "When do units enter and leave (cohorts of entry)?",
        "fr": "Quand les unités entrent-elles et sortent-elles (cohortes d'entrée) ?",
    },
    summary="Share of each cohort of entry still observed, and the entries and exits by period.",
    wave=2,
    gallery=(
        GalleryExample(
            "entry_exit_cohorts",
            "Countries by year of entry: how long each cohort stays, and who enters and leaves.",
            (),
            {},
        ),
    ),
    options=("time", "style"),
    relies_on=("attrition", "gap_types"),
)


@register_kind("entry_exit_cohorts", SPEC)
def entry_exit_cohorts(
    panel: ExtendedPanelLike,
    *,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the cohorts of entry and the entries and exits of each period.

    Parameters
    ----------
    panel
        The declared panel.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the colour map of the cohorts, and
        its first two colours for the entries and the exits.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the bars are named in the figure.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If the time window holds no observation.
    """
    with open_canvas(
        "entry_exit_cohorts",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        n_cohorts, n_periods = data.share.shape
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(1.3 * theme_in_use.panel_height, 3.4 + 0.12 * n_cohorts)
            )
        top, bottom = fig.subplots(
            2, 1, sharex=True, gridspec_kw={"height_ratios": [2.0, 1.0], "hspace": 0.08}
        )
        image, reduced = draw_heat(
            top, data.share, cmap=canvas.cmap, vmin=0.0, vmax=1.0, bad=theme_in_use.background
        )
        top.grid(False)
        step = max(1, -(-n_cohorts // 12))
        rows = np.arange(0, n_cohorts, step)
        names = calendar.labels(data.cohorts[rows])
        top.set_yticks(
            rows,
            [
                label("viz.label.eec_cohort", canvas.lang, period=name, n=int(data.size[row]))
                for name, row in zip(names, rows, strict=True)
            ],
            fontsize="x-small",
        )
        top.set_ylabel(label("viz.label.eec_y", canvas.lang))
        bar = fig.colorbar(image, ax=[top, bottom], shrink=0.6, pad=0.02, fraction=0.04)
        bar.set_ticks([0.0, 0.5, 1.0], labels=["0", "50", "100"])
        bar.set_label(label("viz.label.eec_bar", canvas.lang))
        bar.outline.set_visible(False)
        x = np.arange(n_periods)
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        bottom.bar(x, data.entries, width=0.8, color=first, zorder=3)
        bottom.bar(x, -data.exits, width=0.8, color=second, zorder=3)
        bottom.axhline(0, color=theme_in_use.ink, linewidth=0.8, zorder=4)
        bottom.set_ylabel(label("viz.label.eec_units", canvas.lang))
        bottom.text(
            0.01,
            0.95,
            label("viz.label.eec_enter", canvas.lang),
            transform=bottom.transAxes,
            color=first,
            va="top",
            fontsize="small",
        )
        bottom.text(
            0.01,
            0.05,
            label("viz.label.eec_leave", canvas.lang),
            transform=bottom.transAxes,
            color=second,
            va="bottom",
            fontsize="small",
        )
        ticks = np.arange(0, n_periods, max(1, -(-n_periods // 8)))
        bottom.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        bottom.set_xlim(-0.5, n_periods - 0.5)
        bottom.set_xlabel(panel.time_name)
        bottom.text(
            0.99,
            -0.45,
            label("viz.label.eec_note", canvas.lang, initial=data.n_initial, n=data.n_units),
            transform=bottom.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        if reduced.reduced:
            top.set_ylabel(label("viz.label.eec_y", canvas.lang))
        canvas.default_title = label("viz.label.eec_title", canvas.lang)
        return fig


__all__ = ["entry_exit_cohorts"]
