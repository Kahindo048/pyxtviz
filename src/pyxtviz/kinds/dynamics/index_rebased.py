"""``index_rebased``: how units move relative to a base period (base 100).

Every unit's value is divided by its own value in the base period and multiplied by 100, so that
units of very different size can be compared by their growth.  The thick line is the median of all
the units that have an index, the band their middle half; a sample of units is drawn thin, those
named in ``highlight`` in colour.  The vertical line marks the base period, where every line is at
100.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.index_rebased import BASE, DEFAULT_SAMPLE
from pyxtviz.data.dynamics.index_rebased import index_rebased as compute
from pyxtviz.draw.bands import draw_band
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ir_y": {
            "en": "Index (base period = 100)",
            "fr": "Indice (période de base = 100)",
        },
        "viz.label.ir_note": {
            "en": "thick: median of {n} units; band: middle half{left}",
            "fr": "trait épais : médiane de {n} unités ; bande : moitié centrale{left}",
        },
        "viz.label.ir_left": {
            "en": "; {n} units without a value in the base period are left out",
            "fr": " ; {n} unités sans valeur dans la période de base sont écartées",
        },
        "viz.label.ir_title": {
            "en": "{name} as an index, {base} = 100",
            "fr": "{name} en indice, {base} = 100",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "How do the units move relative to a base period (base 100)?",
        "fr": "Comment les unités évoluent-elles par rapport à une période de base (base 100) ?",
    },
    summary="Each unit's variable divided by its value in a base period, times 100.",
    wave=2,
    gallery=(
        GalleryExample(
            "index_rebased",
            "Output of 30 countries as an index, with the median of all of them.",
            ("output",),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("index_rebased", SPEC)
def index_rebased(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    base: Any = None,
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
    """Draw each unit's variable as an index relative to a base period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    base
        The base period, as a value of the time variable (a year, a date); default: the first
        period of the window.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 30).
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
        Accepted for uniformity; the note names the thick line and the band.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the indices are drawn on.

    Raises
    ------
    VizError
        If the base period is outside the window or no unit has a usable value in it.
    """
    import matplotlib

    with open_canvas(
        "index_rebased",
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
            base=base,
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
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base_width = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        drawn = data.codes
        for row in range(data.index.shape[0]):
            code = int(drawn[row])
            if code in marked:
                continue
            axes.plot(
                x,
                data.index[row],
                color=theme_in_use.grey,
                linewidth=0.7 * base_width,
                alpha=0.7,
                zorder=2,
            )
        draw_band(axes, x, data.q1, data.q3, color=colours[0], alpha=0.2, zorder=1.8)
        axes.plot(x, data.median, color=colours[0], linewidth=1.8 * base_width, zorder=4)
        for row in range(data.index.shape[0]):
            code = int(drawn[row])
            if code not in marked:
                continue
            colour = colours[(1 + marked[code]) % len(colours)]
            axes.plot(x, data.index[row], color=colour, linewidth=1.2 * base_width, zorder=5)
            seen = np.flatnonzero(np.isfinite(data.index[row]))
            if seen.size:
                axes.annotate(
                    str(data.labels[row]),
                    (x[seen[-1]], data.index[row][seen[-1]]),
                    xytext=(3, 0),
                    textcoords="offset points",
                    fontsize="small",
                    color=colour,
                    va="center",
                )
        axes.axhline(BASE, color=theme_in_use.ink, linewidth=0.8, linestyle=":", zorder=3)
        base_x = float(time_axis_values(calendar, np.array([data.base_position]))[0])
        axes.axvline(base_x, color=theme_in_use.muted, linewidth=0.8, zorder=1)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.ir_y", canvas.lang))
        format_time_axis(axes, calendar)
        notes = [
            label(
                "viz.label.ir_note",
                canvas.lang,
                n=data.n_with_base,
                left=label("viz.label.ir_left", canvas.lang, n=data.n_without_base)
                if data.n_without_base
                else "",
            )
        ]
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sample_text:
            axes.set_title(sample_text, loc="right", fontsize="small", color=theme_in_use.muted)
        axes.text(
            0.99,
            -0.2,
            notes[0],
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.ir_title",
            canvas.lang,
            name=data.variable,
            base=calendar.labels(np.array([data.base_position]))[0],
        )
        return axes


__all__ = ["index_rebased"]
