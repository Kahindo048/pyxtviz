"""``sorted_dot_plot``: where each unit stood in two periods (dumbbell chart).

One row per unit, sorted: an open dot at its value in the first period, a filled dot at its value
in the last one, and a bar between them, in the first colour when the value rose and in the second
when it fell.  Rows are sorted by the last value (the default), the first value or the change.  A
long bar is a unit that moved a lot; a bar that crosses its neighbours is a unit that changed
places.  Units named in ``highlight`` have their name in colour.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.sorted_dot_plot import DEFAULT_SAMPLE
from pyxtviz.data.heterogeneity.sorted_dot_plot import sorted_dot_plot as compute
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
        "viz.label.sdp_rose": {"en": "rose", "fr": "en hausse"},
        "viz.label.sdp_fell": {"en": "fell", "fr": "en baisse"},
        "viz.label.sdp_note": {
            "en": "open dot: {first}; filled dot: {last}; {n} of {total} units have both",
            "fr": "point vide : {first} ; point plein : {last} ; {n} unités sur {total} ont les "
            "deux",
        },
        "viz.label.sdp_title": {
            "en": "{name}: {first} to {last}",
            "fr": "{name} : de {first} à {last}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "How did the units move between two periods (dumbbell chart)?",
        "fr": "Comment les unités ont-elles bougé entre deux périodes (haltères) ?",
    },
    summary="Each unit's value in a first and a last period, joined by a bar, sorted.",
    wave=2,
    gallery=(
        GalleryExample(
            "sorted_dot_plot",
            "Output of 30 countries in the first and the last year, sorted by the last one.",
            ("output",),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("sorted_dot_plot", SPEC)
def sorted_dot_plot(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: Sequence[Any] | None = None,
    sort: Literal["end", "start", "change"] = "end",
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
    """Draw each unit's value in two periods as a dumbbell.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    periods
        Two different values of the time variable to compare; default: the first and the last
        period of the window.
    sort
        ``"end"`` (default), ``"start"`` or ``"change"``: how the units are ordered.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 30).
    seed
        Seed of the random draw.
    highlight
        Labels of units whose name is drawn in colour (at most three).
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
        Name of a palette, a list of colours or a ``Palette``; the first two colours are the bars
        that rose and fell.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the two colours.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dumbbells are drawn on.

    Raises
    ------
    VizError
        If ``sort`` is unknown, ``periods`` is not two different periods, or no unit has a value in
        both.
    """
    with open_canvas(
        "sorted_dot_plot",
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
            periods=periods,
            sort=sort,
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
        k = data.labels.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.3 + 0.2 * min(k, 80))
            )
        rose, fell = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        rows = np.arange(k)
        up = data.change >= 0
        for mask, colour in ((up, rose), (~up, fell)):
            axes.hlines(
                rows[mask], data.start[mask], data.end[mask], color=colour, linewidth=2.2, zorder=3
            )
        axes.scatter(
            data.start,
            rows,
            s=34,
            facecolor=theme_in_use.background,
            edgecolor=np.where(up, rose, fell),
            linewidth=1.3,
            zorder=4,
        )
        axes.scatter(data.end, rows, s=34, color=np.where(up, rose, fell), zorder=5)
        axes.set_ylim(k - 0.5, -0.5)  # the first row on top
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        shown_rows: list[int] = (
            [int(r) for r in rows]
            if k <= _NAMED_UP_TO
            else [i for i, c in enumerate(data.codes.tolist()) if c in marked]
        )
        axes.set_yticks(
            shown_rows,
            [str(data.labels[i]) for i in shown_rows],
            fontsize="x-small" if k > 24 else None,
        )
        for tick, row in zip(axes.get_yticklabels(), shown_rows, strict=True):
            code = int(data.codes[row])
            if code in marked:
                tick.set_color(canvas.colors[(1 + marked[code]) % len(canvas.colors)])
                tick.set_fontweight("bold")
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(data.variable)
        first_name, last_name = calendar.labels(data.positions)
        axes.legend(
            handles=[
                Patch(facecolor=rose, label=label("viz.label.sdp_rose", canvas.lang)),
                Patch(facecolor=fell, label=label("viz.label.sdp_fell", canvas.lang)),
            ],
            frameon=False,
            loc="lower right",
        )
        axes.annotate(
            label(
                "viz.label.sdp_note",
                canvas.lang,
                first=first_name,
                last=last_name,
                n=data.n_both,
                total=data.n_units,
            ),
            (1.0, 0.0),
            xycoords="axes fraction",
            xytext=(0, -34),
            textcoords="offset points",
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sample_text:
            axes.set_title(sample_text, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.sdp_title", canvas.lang, name=data.variable, first=first_name, last=last_name
        )
        return axes


__all__ = ["sorted_dot_plot"]
