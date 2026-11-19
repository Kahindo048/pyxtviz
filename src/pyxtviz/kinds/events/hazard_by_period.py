"""``hazard_by_period``: the share of the units observed that enter or leave, period by period.

Two lines over the calendar: the entry rate (the share of the units observed in a period that were
not observed before) and the exit rate, or hazard of leaving (the share that are not observed after
it).  The first period has no entry rate and the last no exit rate: the units observed there are
initial or may go on.  A hole in the history of a unit is not an exit.  The note gives the pooled
rates over all the periods.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.ticker import PercentFormatter
from pyxtpanel.extend import Lang, register_messages

from pyxtviz.data.events.hazard_by_period import hazard_by_period as compute
from pyxtviz.draw.labels import end_labels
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
        "viz.label.hz_entry": {"en": "entries", "fr": "entrées"},
        "viz.label.hz_exit": {"en": "exits", "fr": "sorties"},
        "viz.label.hz_ylabel": {
            "en": "Share of the units observed",
            "fr": "Part des unités observées",
        },
        "viz.label.hz_note": {
            "en": "average per period: entries {entry:.1%}, exits {leave:.1%}",
            "fr": "moyenne par période : entrées {entry:.1%}, sorties {leave:.1%}",
        },
        "viz.label.hz_title": {
            "en": "Units entering and leaving, period by period",
            "fr": "Unités qui entrent et qui sortent, période par période",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "What share of the units enters or leaves at each period?",
        "fr": "Quelle proportion d'unités entre ou sort à chaque période ?",
    },
    summary="The entry rate and the exit rate (hazard of leaving) of the units observed.",
    wave=3,
    gallery=(
        GalleryExample(
            "hazard_by_period",
            "The share of the countries observed that enter and that leave at each year.",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("attrition",),
)


@register_kind("hazard_by_period", SPEC)
def hazard_by_period(
    panel: Any,
    *,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the share of the units observed that enter and leave in each period.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the
        entries and the exits.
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
        If ``panel`` is not a ``PanelData``.
    """
    import matplotlib

    with open_canvas(
        "hazard_by_period",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.1
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        axes.plot(x, data.entry_rate, color=first, linewidth=1.4 * base, marker="o", markersize=4)
        axes.plot(
            x,
            data.exit_rate,
            color=second,
            linewidth=1.4 * base,
            marker="s",
            markersize=4,
            linestyle="--",
        )
        axes.set_ylim(bottom=0)
        axes.yaxis.set_major_formatter(PercentFormatter(1.0))
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.hz_ylabel", canvas.lang))
        format_time_axis(axes, calendar)
        end_labels(
            axes,
            x,
            [data.entry_rate, data.exit_rate],
            [label("viz.label.hz_entry", canvas.lang), label("viz.label.hz_exit", canvas.lang)],
            [first, second],
        )
        axes.text(
            0.0,
            -0.2,
            label(
                "viz.label.hz_note",
                canvas.lang,
                entry=data.pooled_entry_rate,
                leave=data.pooled_exit_rate,
            ),
            transform=axes.transAxes,
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.hz_title", canvas.lang)
        return axes


__all__ = ["hazard_by_period"]
