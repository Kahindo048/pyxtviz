"""``pretrend_check``: did the treated and control units move alike before the event.

The treated units and the controls (units not yet treated on the same dates, or never treated),
each shifted by its own mean before the event, followed from some periods before the event to some
after it; their gap is drawn as a dashed line.  Two groups that moved alike before the event give
lines that stay together, and a gap that is flat around 0, to the left of the event; the figure
writes the slope of the gap before the event.  It is a description, not a test: no uncertainty is
drawn, and a control unit may serve several cohorts.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.pretrend_check import DEFAULT_WINDOW
from pyxtviz.data.events.pretrend_check import pretrend_check as compute
from pyxtviz.draw.labels import end_labels
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.pt_xlabel": {
            "en": "Periods from the event ({event})",
            "fr": "Périodes depuis l'événement ({event})",
        },
        "viz.label.pt_ylabel": {
            "en": "{name}, minus its mean before the event",
            "fr": "{name}, moins sa moyenne avant l'événement",
        },
        "viz.label.pt_treated": {"en": "treated ({n})", "fr": "traitées ({n})"},
        "viz.label.pt_control": {
            "en": "not yet treated ({n})",
            "fr": "pas encore traitées ({n})",
        },
        "viz.label.pt_gap": {"en": "gap", "fr": "écart"},
        "viz.label.pt_note": {
            "en": "slope of the gap before the event: {slope:+.3g} per period; {cohorts} cohorts",
            "fr": "pente de l'écart avant l'événement : {slope:+.3g} par période ; "
            "{cohorts} cohortes",
        },
        "viz.label.pt_note_noslope": {
            "en": "{cohorts} cohorts compared",
            "fr": "{cohorts} cohortes comparées",
        },
        "viz.label.pt_title": {
            "en": "{name}: treated units and controls around the event",
            "fr": "{name} : unités traitées et témoins autour de l'événement",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "Did the treated and control units follow the same trends before the event?",
        "fr": "Les unités traitées et témoins suivaient-elles les mêmes tendances avant "
        "l'événement ?",
    },
    summary="Treated units and not-yet-treated controls around the event, and their gap.",
    wave=2,
    gallery=(
        GalleryExample(
            "pretrend_check",
            "Growth of the countries that adopt the reform and of those not yet reformed on the "
            "same dates, each shifted by its mean before the event, and the gap between them.",
            ("growth",),
            {"indicator": "reform"},
        ),
    ),
    options=("variables", "style"),
    relies_on=("event_time",),
)


@register_kind("pretrend_check", SPEC)
def pretrend_check(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw treated units and controls around the event, and the gap between them.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    window
        ``(start, end)`` in periods from the event, ``start < 0 <= end`` (default ``(-5, 3)``);
        an end ``None`` goes as far as the data.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the treated
        units, the second the gap.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lines are named at their end.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If ``window`` is invalid or has no period before the event, the event is not defined, or
        no cohort has both treated units and controls.
    """
    import matplotlib

    with open_canvas(
        "pretrend_check",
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
            indicator=indicator,
            event_period=event_period,
            window=window,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.1
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = data.steps.astype(float)
        treated_colour, gap_colour = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        axes.axvspan(-0.5, x[-1] + 0.5, color=theme_in_use.grid, alpha=0.5, zorder=0, linewidth=0)
        axes.axhline(0.0, color=theme_in_use.muted, linewidth=0.6, zorder=1)
        axes.plot(x, data.control_mean, color=theme_in_use.grey, linewidth=1.5 * base, zorder=3)
        axes.plot(x, data.treated_mean, color=treated_colour, linewidth=1.5 * base, zorder=4)
        axes.plot(x, data.gap, color=gap_colour, linewidth=1.1 * base, linestyle="--", zorder=5)
        axes.axvline(-0.5, color=theme_in_use.muted, linewidth=0.8, linestyle=":", zorder=2)
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.set_xlabel(label("viz.label.pt_xlabel", canvas.lang, event=data.event))
        axes.set_ylabel(label("viz.label.pt_ylabel", canvas.lang, name=data.variable))
        end_labels(
            axes,
            x,
            [data.treated_mean, data.control_mean, data.gap],
            [
                label("viz.label.pt_treated", canvas.lang, n=data.n_treated),
                label("viz.label.pt_control", canvas.lang, n=data.n_control),
                label("viz.label.pt_gap", canvas.lang),
            ],
            [treated_colour, theme_in_use.muted, gap_colour],
        )
        key = "viz.label.pt_note" if np.isfinite(data.slope) else "viz.label.pt_note_noslope"
        note = axes.text(
            0.0,
            -0.2,
            label(key, canvas.lang, slope=data.slope, cohorts=data.n_cohorts),
            transform=axes.transAxes,
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        wrap_to_axes(note, axes)
        canvas.default_title = label("viz.label.pt_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["pretrend_check"]
