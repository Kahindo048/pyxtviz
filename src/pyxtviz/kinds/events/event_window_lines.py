"""``event_window_lines``: what the variable does around the event, unit by unit and on average.

The time is the distance to the event of each treated unit (0 in the event period, negative
before): each unit's line in grey, the mean over all the treated units in a thick colour line, a
dotted vertical line at the event.  With ``rebase=True`` each unit is shifted by its mean before
the event, so that the lines start around 0.  The event is the first period in which a 0/1
indicator is non-zero, or the period given by a column.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.event_window_lines import DEFAULT_SAMPLE, DEFAULT_WINDOW
from pyxtviz.data.events.event_window_lines import event_window_lines as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.draw.labels import end_label
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ew_xlabel": {
            "en": "Periods from the event ({event})",
            "fr": "Périodes depuis l'événement ({event})",
        },
        "viz.label.ew_ylabel_rebased": {
            "en": "{name}, minus its mean before the event",
            "fr": "{name}, moins sa moyenne avant l'événement",
        },
        "viz.label.ew_mean": {"en": "Mean of {n} units", "fr": "Moyenne de {n} unités"},
        "viz.label.ew_event": {"en": "event", "fr": "événement"},
        "viz.label.ew_dropped": {
            "en": "{n} units left out: none observed before the event",
            "fr": "{n} unités écartées : aucune observation avant l'événement",
        },
        "viz.label.ew_title": {
            "en": "{name} around the event of {n} treated units",
            "fr": "{name} autour de l'événement de {n} unités traitées",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "What does the variable do around the event, unit by unit and on average?",
        "fr": "Que fait la variable autour de l'événement, unité par unité et en moyenne ?",
    },
    summary="The variable against the time from the event: each treated unit, and their mean.",
    wave=1,
    gallery=(
        GalleryExample(
            "event_window_lines",
            "Income around the reform of each country, each country in grey shifted by its own "
            "mean before the reform, and the mean of all of them in colour.",
            ("income",),
            {"indicator": "reform", "rebase": True},
        ),
    ),
    options=("variables", "units", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("event_time",),
)


@register_kind("event_window_lines", SPEC)
def event_window_lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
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
    """Draw the variable around the event of each treated unit, and the mean of all of them.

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
        ``(start, end)`` in periods from the event, ``start <= 0 <= end`` (default ``(-5, 5)``);
        an end ``None`` goes as far as the data, ``window=None`` takes the whole span.
    rebase
        Subtract from each unit its own mean over the periods before the event (units with no
        such observation are left out, and the figure says so).
    units
        Labels of the treated units to draw instead of all of them, or one of ``"top"``,
        ``"bottom"`` and ``"most_varying"``.
    sample
        Treated units drawn when more are treated (a random sample fixed by ``seed``; default 200).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (a unit never treated has no line).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the mean.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the mean and the event are named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If both or neither of ``indicator`` and ``event_period`` are given, ``window`` is invalid,
        no unit has an event or is observed in the window.
    """
    import matplotlib

    with open_canvas(
        "event_window_lines",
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
            rebase=rebase,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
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
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        grey: list[np.ndarray] = []
        for line in data.lines:
            steps, values = line.broken()
            x = steps.astype(float)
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
                    alpha=0.5 if len(grey) < 200 else 0.3,
                    zorder=2,
                    rasterized=len(grey) > 100,
                )
            )
            axes.autoscale_view()
        x_mean = data.steps.astype(float)
        mean_colour = canvas.colors[0]
        axes.plot(x_mean, data.mean, color=mean_colour, linewidth=1.6 * base, zorder=5)
        end_label(
            axes,
            x_mean,
            data.mean,
            label("viz.label.ew_mean", canvas.lang, n=data.n_treated),
            color=mean_colour,
            bbox={
                "facecolor": theme_in_use.background,
                "edgecolor": "none",
                "alpha": 0.8,
                "pad": 1.5,
            },
            zorder=6,
        )
        axes.axvline(0.0, color=theme_in_use.muted, linewidth=0.8, linestyle=":", zorder=3)
        axes.annotate(
            label("viz.label.ew_event", canvas.lang),
            xy=(0.0, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(3, -3),
            textcoords="offset points",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        if rebase:
            axes.axhline(0.0, color=theme_in_use.muted, linewidth=0.6, zorder=1)
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.set_xlabel(label("viz.label.ew_xlabel", canvas.lang, event=data.event))
        axes.set_ylabel(
            label("viz.label.ew_ylabel_rebased", canvas.lang, name=data.variable)
            if rebase
            else data.variable
        )
        notes = [
            sample_note(len(data.lines), data.n_treated, data.selection.seed, canvas.lang),
            label("viz.label.ew_dropped", canvas.lang, n=data.n_dropped) if data.n_dropped else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            corner_note(axes, note, color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.ew_title", canvas.lang, name=data.variable, n=data.n_treated
        )
        return axes


__all__ = ["event_window_lines"]
