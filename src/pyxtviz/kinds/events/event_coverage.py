"""``event_coverage``: which periods around the event are observed for the treated units.

The share of the treated units observed at each step from the event (0 in the event period,
negative before it), as a filled step line, with the *common window* shaded: the run of consecutive
steps in which every treated unit (or the share asked for) is observed.  Read it before choosing
the window of an event study: outside the shaded part, the units observed are not the same from one
step to the next, so that a change from a step to the next may only be a change of composition.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.ticker import MaxNLocator, PercentFormatter
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.event_coverage import event_coverage as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ec_xlabel": {
            "en": "Periods from the event ({event})",
            "fr": "Périodes depuis l'événement ({event})",
        },
        "viz.label.ec_ylabel": {
            "en": "Treated units observed",
            "fr": "Unités traitées observées",
        },
        "viz.label.ec_window_all": {
            "en": "all {n} treated units observed from {start} to {end}",
            "fr": "les {n} unités traitées sont observées de {start} à {end}",
        },
        "viz.label.ec_window_share": {
            "en": "{share:.0%} or more of the {n} treated units observed from {start} to {end}",
            "fr": "{share:.0%} ou plus des {n} unités traitées observées de {start} à {end}",
        },
        "viz.label.ec_window_none": {
            "en": "no step is observed for {share:.0%} of the {n} treated units",
            "fr": "aucune période n'est observée pour {share:.0%} des {n} unités traitées",
        },
        "viz.label.ec_event": {"en": "event", "fr": "événement"},
        "viz.label.ec_title": {
            "en": "Periods observed around the event",
            "fr": "Périodes observées autour de l'événement",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "Which window around the event is observed for all the units?",
        "fr": "Quelle fenêtre autour de l'événement est observée pour toutes les unités ?",
    },
    summary="The share of treated units observed at each period from the event, and the window.",
    wave=3,
    gallery=(
        GalleryExample(
            "event_coverage",
            "The share of countries observed at each year from their reform; the shaded years are "
            "observed for every country.",
            (),
            {"indicator": "reform"},
        ),
    ),
    options=("style",),
    relies_on=("event_time",),
)


@register_kind("event_coverage", SPEC)
def event_coverage(
    panel: ExtendedPanelLike,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    required: float = 1.0,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the share of treated units observed at each period from the event.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    required
        Share of the treated units that must be observed for a step to be in the shaded common
        window, above 0 and at most 1 (default 1: every treated unit).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the coverage.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the window is named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the coverage is drawn on.

    Raises
    ------
    VizError
        If ``required`` is invalid or the event is not defined (give exactly one of ``indicator``
        and ``event_period``).
    """
    with open_canvas(
        "event_coverage",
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
            indicator=indicator,
            event_period=event_period,
            required=required,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 0.9
            )
        colour = canvas.colors[0]
        x = data.steps.astype(float)
        if data.window is not None:
            axes.axvspan(
                data.window[0] - 0.5,
                data.window[1] + 0.5,
                color=theme_in_use.grid,
                alpha=0.8,
                linewidth=0,
                zorder=0,
            )
        axes.fill_between(x, data.share, step="mid", color=colour, alpha=0.35, linewidth=0)
        axes.step(x, data.share, where="mid", color=colour, linewidth=1.6, zorder=3)
        axes.axvline(0.0, color=theme_in_use.muted, linewidth=0.8, linestyle=":", zorder=2)
        axes.set_ylim(0, 1.18)
        axes.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        axes.yaxis.set_major_formatter(PercentFormatter(1.0))
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.set_xlabel(label("viz.label.ec_xlabel", canvas.lang, event=data.event))
        axes.set_ylabel(label("viz.label.ec_ylabel", canvas.lang))
        if data.window is None:
            text = label(
                "viz.label.ec_window_none", canvas.lang, share=data.required, n=data.n_treated
            )
        else:
            key = "viz.label.ec_window_all" if data.required >= 1 else "viz.label.ec_window_share"
            text = label(
                key,
                canvas.lang,
                share=data.required,
                n=data.n_treated,
                start=f"{data.window[0]:+d}".replace("+0", "0"),
                end=f"{data.window[1]:+d}".replace("+0", "0"),
            )
        corner_note(axes, text, color=theme_in_use.muted)
        axes.annotate(
            label("viz.label.ec_event", canvas.lang),
            xy=(0.0, 0.0),
            xycoords=("data", "axes fraction"),
            xytext=(3, 3),
            textcoords="offset points",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.ec_title", canvas.lang)
        return axes


__all__ = ["event_coverage"]
