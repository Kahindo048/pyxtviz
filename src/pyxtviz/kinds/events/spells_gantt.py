"""``spells_gantt``: when each unit is in a given state, as a Gantt chart.

One row per unit, with a bar over each spell (a run of consecutive periods) in which the variable
has the chosen value; for a 0/1 indicator, the periods in which it is on.  A spell ends at a change
of value, at a calendar gap or at a missing value.  Units named in ``highlight`` are in colour.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.spells_gantt import DEFAULT_SAMPLE
from pyxtviz.data.events.spells_gantt import spells_gantt as compute
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values, time_step
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: The most unit names written at the side before only the highlighted ones are.
_NAMED_UP_TO = 40

register_messages(
    "viz",
    {
        "viz.label.sg_units_start": {
            "en": "Units, by first period in the state",
            "fr": "Unités, par première période dans l'état",
        },
        "viz.label.sg_units_time": {
            "en": "Units, by time in the state",
            "fr": "Unités, par temps passé dans l'état",
        },
        "viz.label.sg_units_unit": {"en": "Units", "fr": "Unités"},
        "viz.label.sg_never": {
            "en": "{n} of the {total} units drawn are never in the state",
            "fr": "{n} des {total} unités dessinées ne sont jamais dans l'état",
        },
        "viz.label.sg_title": {
            "en": "When each unit has {name} = {state}",
            "fr": "Quand chaque unité a {name} = {state}",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "When is each unit in a given state (spells)?",
        "fr": "Quand chaque unité est-elle dans un état donné (épisodes) ?",
    },
    summary="One bar per spell in a state, one row per unit, ordered by first period in the state.",
    wave=2,
    gallery=(
        GalleryExample(
            "spells_gantt",
            "The years in which each of 40 countries has a reform in force.",
            ("reform",),
            {},
        ),
    ),
    options=("variables", "units", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("spells",),
)


@register_kind("spells_gantt", SPEC)
def spells_gantt(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    sort: str = "start",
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
    """Draw the spells of a state of each unit as a Gantt chart.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete column (at most 50 distinct values), typically a 0/1 indicator; when omitted,
        the first numeric variable that changes over time.
    state
        The value whose spells are drawn (default: the largest value of the variable).
    sort
        ``"start"`` (default: the earliest first period in the state first), ``"time"`` (the most
        time in the state first) or ``"unit"`` (the order of the panel).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 40).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name.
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
        Accepted for uniformity; the bars need no key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the bars are drawn on.

    Raises
    ------
    VizError
        If ``sort`` is invalid, the variable is not discrete, ``state`` is not one of its values
        or no unit drawn is ever in the state.
    """
    with open_canvas(
        "spells_gantt",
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
            state=state,
            sort=sort,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.n_units
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.5 + 0.16 * min(k, 80))
            )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        face = np.array(
            [
                colours[(1 + marked[int(code)]) % len(colours)]
                if int(code) in marked
                else colours[0]
                for code in data.order
            ]
        )
        last = data.spell_start + data.spell_length - 1
        step = time_step(calendar, [*data.spell_start, *last])
        left = time_axis_values(calendar, data.spell_start)
        width = time_axis_values(calendar, last) - left + step
        axes.barh(
            data.spell_row,
            width,
            left=left,
            height=0.7,
            color=face[data.spell_row],
            zorder=3,
        )
        axes.set_ylim(k - 0.5, -0.5)
        if k <= _NAMED_UP_TO:
            axes.set_yticks(
                range(k), [str(u) for u in data.labels], fontsize="x-small" if k > 24 else None
            )
        else:
            named = [i for i, code in enumerate(data.order) if int(code) in marked]
            axes.set_yticks(named, [str(data.labels[i]) for i in named], fontsize="x-small")
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label(f"viz.label.sg_units_{sort}", canvas.lang))
        format_time_axis(axes, calendar)
        never = k - data.n_units_in_state
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
            ),
            label("viz.label.sg_never", canvas.lang, n=never, total=k) if never else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            axes.set_title(note, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.sg_title", canvas.lang, name=data.variable, state=f"{data.state:g}"
        )
        return axes


__all__ = ["spells_gantt"]
