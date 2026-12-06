"""``treatment_rollout``: in which order are the units treated (a staggered adoption).

A map with one row per unit and one column per period: the cells where the 0/1 indicator is on
are drawn in the strong colour, those where it is off in a light tint of it, and the cells not
observed in grey.  The units are put in the order of their event (the earliest at the top, the
units never treated at the bottom, separated by a thin line), so that a staggered adoption shows as
a staircase.  A map of more than a thousand units is summarised in blocks of neighbouring rows, and
the figure says so.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from matplotlib.colors import ListedColormap, to_hex, to_rgb
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.treatment_rollout import treatment_rollout as compute
from pyxtviz.draw.annotate import legend_below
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
        "viz.label.tr_units_event": {
            "en": "Units, the earliest event first",
            "fr": "Unités, l'événement le plus précoce d'abord",
        },
        "viz.label.tr_units": {"en": "Units", "fr": "Unités"},
        "viz.label.tr_treated": {"en": "Treated", "fr": "Traité"},
        "viz.label.tr_untreated": {"en": "Not treated", "fr": "Non traité"},
        "viz.label.tr_unseen": {"en": "Not observed", "fr": "Non observé"},
        "viz.label.tr_blocks": {
            "en": "each row is the summary of {n} neighbouring units",
            "fr": "chaque ligne résume {n} unités voisines",
        },
        "viz.label.tr_title": {
            "en": "{name}: {k} of {n} units treated, in {m} different periods",
            "fr": "{name} : {k} unités traitées sur {n}, en {m} périodes différentes",
        },
        "viz.label.tr_title_none": {
            "en": "{name}: no unit is treated in these {n} units",
            "fr": "{name} : aucune unité traitée parmi ces {n} unités",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "In which order are the units treated (a staggered rollout)?",
        "fr": "Dans quel ordre les unités sont-elles traitées (déploiement échelonné) ?",
    },
    summary="A map of the treatment of each unit in each period, the earliest event first.",
    wave=1,
    gallery=(
        GalleryExample(
            "treatment_rollout",
            "The staggered reform: each country switches it on in its own year, the earliest at "
            "the top, the countries never treated at the bottom.",
            ("reform",),
            {},
        ),
    ),
    options=("time", "style"),
    relies_on=("event_time",),
)

#: With this many units or fewer, each row is named at the side of the map.
_NAMED_UP_TO = 40

#: How much of the strong colour is left in the colour of a cell not treated.
_TINT = 0.2


def _tint(colour: str, background: str) -> str:
    """Return ``colour`` mixed with the background: a light version of the strong colour."""
    strong, soft = np.array(to_rgb(colour)), np.array(to_rgb(background))
    return to_hex(soft + _TINT * (strong - soft))


@register_kind("treatment_rollout", SPEC)
def treatment_rollout(
    panel: ExtendedPanelLike,
    indicator: str | None = None,
    *,
    sort: Literal["event", "unit"] = "event",
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the treatment of each unit in each period, the earliest event first.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of the 0/1 column that is non-zero when the unit is treated.  The event of a unit is
        the first period in which it is non-zero.
    sort
        ``"event"`` (default: the earliest event first, the units never treated last) or
        ``"unit"`` (the order of the panel).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the treated.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` to leave out the key of the three colours (default: shown).

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``indicator`` is missing, ``sort`` is not ``"event"`` or ``"unit"``, or no unit has an
        event.
    """
    with open_canvas(
        "treatment_rollout",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, indicator, sort=sort, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        treated_colour = canvas.colors[0]
        untreated_colour = _tint(treated_colour, theme_in_use.background)
        _, reduced = draw_heat(
            axes,
            data.grid,
            cmap=ListedColormap([untreated_colour, treated_colour]),
            vmin=0.0,
            vmax=1.0,
            bad=theme_in_use.grid,
            how="max",
        )
        n = data.positions.size
        ticks = np.arange(0, n, max(1, -(-n // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.grid(False)
        axes.set_xlabel(panel.time_name)
        if data.n_units <= _NAMED_UP_TO:
            axes.set_yticks(
                range(data.n_units), [str(unit) for unit in data.labels], fontsize="x-small"
            )
        else:
            axes.set_yticks([])
        ordered = "viz.label.tr_units_event" if sort == "event" else "viz.label.tr_units"
        axes.set_ylabel(label(ordered, canvas.lang))
        if sort == "event" and 0 < data.n_treated < data.n_units:  # the units never treated
            axes.axhline(
                data.n_treated - 0.5, color=theme_in_use.muted, linewidth=0.6, linestyle=":"
            )
        if legend is not False:
            handles = [
                Patch(
                    facecolor=treated_colour,
                    edgecolor="none",
                    label=label("viz.label.tr_treated", canvas.lang),
                ),
                Patch(
                    facecolor=untreated_colour,
                    edgecolor=theme_in_use.muted,
                    label=label("viz.label.tr_untreated", canvas.lang),
                ),
            ]
            if not np.isfinite(data.grid).all():
                handles.append(
                    Patch(
                        facecolor=theme_in_use.grid,
                        edgecolor=theme_in_use.muted,
                        label=label("viz.label.tr_unseen", canvas.lang),
                    )
                )
            legend_below(axes, handles)
        if reduced.row_block > 1:
            axes.text(
                0.99,
                -0.16,
                label("viz.label.tr_blocks", canvas.lang, n=reduced.row_block),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        key = "viz.label.tr_title" if data.n_treated else "viz.label.tr_title_none"
        canvas.default_title = label(
            key,
            canvas.lang,
            name=data.indicator,
            k=data.n_treated,
            n=data.n_units,
            m=data.cohorts.size,
        )
        return axes


__all__ = ["treatment_rollout"]
