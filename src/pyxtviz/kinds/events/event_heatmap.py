"""``event_heatmap``: every treated unit around its event, on one map.

A map with one row per treated unit and one column per period from the event (0 in the event
period, negative before it), coloured by the value of the variable; a dotted vertical line is the
start of the event.  The rows are in the order of the event (the earliest adopters at the top)
unless ``sort`` says otherwise.  With ``rebase=True`` the colour is the change from the unit's own
mean before the event, on a scale centred on 0.  A map of more than a thousand units is summarised
in blocks of neighbouring rows, and the figure says so.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.event_heatmap import event_heatmap as compute
from pyxtviz.data.events.event_window_lines import DEFAULT_WINDOW
from pyxtviz.draw.heat import draw_heat
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.eh_xlabel": {
            "en": "Periods from the event ({event})",
            "fr": "Périodes depuis l'événement ({event})",
        },
        "viz.label.eh_ylabel_event": {
            "en": "Treated units, the earliest event first",
            "fr": "Unités traitées, l'événement le plus précoce d'abord",
        },
        "viz.label.eh_ylabel_mean": {
            "en": "Treated units, the highest mean first",
            "fr": "Unités traitées, la moyenne la plus haute d'abord",
        },
        "viz.label.eh_ylabel_unit": {"en": "Treated units", "fr": "Unités traitées"},
        "viz.label.eh_bar_rebased": {
            "en": "{name}, minus its mean before the event",
            "fr": "{name}, moins sa moyenne avant l'événement",
        },
        "viz.label.eh_blocks": {
            "en": "each row is the mean of {n} neighbouring units",
            "fr": "chaque ligne est la moyenne de {n} unités voisines",
        },
        "viz.label.eh_dropped": {
            "en": "{n} units left out: none observed before the event",
            "fr": "{n} unités écartées : aucune observation avant l'événement",
        },
        "viz.label.eh_title": {
            "en": "{name} around the event, unit by unit",
            "fr": "{name} autour de l'événement, unité par unité",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "What does the variable do around the event, for every treated unit at once?",
        "fr": "Que fait la variable autour de l'événement, pour chaque unité traitée à la fois ?",
    },
    summary="A map of the variable for every treated unit (rows) and every period from its event.",
    wave=2,
    gallery=(
        GalleryExample(
            "event_heatmap",
            "Income of every country around its reform, as the change from its own mean before "
            "the reform; the earliest reforms at the top.",
            ("income",),
            {"indicator": "reform", "rebase": True},
        ),
    ),
    options=("variables", "style"),
    relies_on=("event_time",),
)

#: With this many units or fewer, each row is named at the side of the map.
_NAMED_UP_TO = 40


@register_kind("event_heatmap", SPEC)
def event_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
    sort: str = "event",
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw a map of a variable over the treated units and the periods from their event.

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
        such observation are left out, and the figure says so); the scale is then centred on 0.
    sort
        ``"event"`` (default: the earliest event first), ``"mean"`` (the highest mean first) or
        ``"unit"`` (the order of the panel).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A sequential palette for the scale (default ``viridis``), or a diverging one with
        ``rebase=True``; others are ignored.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``sort`` or ``window`` is invalid, the event is not defined (give exactly one of
        ``indicator`` and ``event_period``), or no treated unit is observed in the window.
    """
    with open_canvas(
        "event_heatmap",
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
            sort=sort,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        limit = float(np.nanmax(np.abs(data.grid))) if rebase else None
        image, reduced = draw_heat(
            axes,
            data.grid,
            cmap=canvas.diverging_cmap if rebase else canvas.cmap,
            vmin=-limit if limit is not None else None,
            vmax=limit,
            bad=theme_in_use.grid,
        )
        first = int(data.steps[0])
        if first <= 0 <= int(data.steps[-1]):
            axes.axvline(
                -first - 0.5, color=theme_in_use.ink, linewidth=0.9, linestyle=":", zorder=4
            )
        n = data.steps.size
        stride = max(1, -(-n // 10))
        ticks = np.flatnonzero(data.steps % stride == 0)
        axes.set_xticks(ticks, [str(int(data.steps[i])) for i in ticks])
        axes.grid(False)
        axes.set_xlabel(label("viz.label.eh_xlabel", canvas.lang, event=data.event))
        if data.n_units <= _NAMED_UP_TO:
            axes.set_yticks(
                range(data.n_units), [str(unit) for unit in data.labels], fontsize="x-small"
            )
        else:
            axes.set_yticks([])
        axes.set_ylabel(label(f"viz.label.eh_ylabel_{data.sort}", canvas.lang))
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.85, pad=0.02, fraction=0.04)
        bar.set_label(
            label("viz.label.eh_bar_rebased", canvas.lang, name=data.variable)
            if rebase
            else data.variable
        )
        bar.outline.set_visible(False)
        notes = []
        if reduced.row_block > 1:
            notes.append(label("viz.label.eh_blocks", canvas.lang, n=reduced.row_block))
        if data.n_dropped:
            notes.append(label("viz.label.eh_dropped", canvas.lang, n=data.n_dropped))
        if notes:
            axes.text(
                0.99,
                -0.16,
                "; ".join(notes),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        canvas.default_title = label("viz.label.eh_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["event_heatmap"]
