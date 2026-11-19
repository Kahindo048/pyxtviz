"""``units_timeline``: the observed life of each unit, as a Gantt chart.

One row per unit, ordered by the period of entry, with a bar over each run of consecutive periods
in which the unit is observed: a unit with holes is several bars, a unit that enters late starts
late and one that leaves early stops early.  Units named in ``highlight`` are drawn in colour.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.units_timeline import DEFAULT_SAMPLE
from pyxtviz.data.structure.units_timeline import units_timeline as compute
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
        "viz.label.ut_units": {"en": "Units, by entry", "fr": "Unités, par entrée"},
        "viz.label.ut_title": {
            "en": "Observed life of the units",
            "fr": "Durée de vie observée des unités",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "What is the observed life of each unit (Gantt chart)?",
        "fr": "Quelle est la durée de vie observée de chaque unité (diagramme de Gantt) ?",
    },
    summary="One bar per run of consecutive periods observed, one row per unit, by entry.",
    wave=2,
    gallery=(
        GalleryExample(
            "units_timeline",
            "The periods in which each of 30 countries is observed, with two of them in colour.",
            (),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("units_timeline", SPEC)
def units_timeline(
    panel: ExtendedPanelLike,
    *,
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
    """Draw the runs of consecutive periods in which each unit is observed.

    Parameters
    ----------
    panel
        The declared panel.
    units
        ``None`` for a sample, or a list of unit labels (this figure has no variable to rank the
        units by).
    sample
        Number of units to draw (default 40).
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
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the units are named on the left.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the bars are drawn on.

    Raises
    ------
    VizError
        If the time window holds no observation or a unit asked for is not in the panel.
    """
    with open_canvas(
        "units_timeline",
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
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.n_units
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.3 + 0.16 * min(k, 80))
            )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        face = [
            colours[(1 + marked[int(code)]) % len(colours)] if int(code) in marked else colours[0]
            for code in data.order
        ]
        last = data.segment_start + data.segment_length - 1
        step = time_step(calendar, [*data.segment_start, *last])
        left = time_axis_values(calendar, data.segment_start)
        axes.barh(
            data.segment_row,
            time_axis_values(calendar, last) - left + step,
            left=left,
            height=0.7,
            color=[face[r] for r in data.segment_row],
            zorder=3,
        )
        axes.set_ylim(k - 0.5, -0.5)  # the earliest entry on top
        if k <= _NAMED_UP_TO:
            axes.set_yticks(
                range(k), [str(u) for u in data.labels], fontsize="x-small" if k > 24 else None
            )
        else:
            named = [i for i, code in enumerate(data.order) if int(code) in marked]
            axes.set_yticks(named, [str(data.labels[i]) for i in named], fontsize="x-small")
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.ut_units", canvas.lang))
        format_time_axis(axes, calendar)
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            axes.set_title(note, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label("viz.label.ut_title", canvas.lang)
        return axes


__all__ = ["units_timeline"]
