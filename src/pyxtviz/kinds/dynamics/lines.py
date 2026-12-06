"""``lines``: the trajectory of each unit, with the mean by period (Stata's ``xtline``).

Moved from ``pyxtpanel`` (its ``plot(kind="lines")``): same name, same arguments (``n_units`` is
now ``sample``, and still accepted), same look under the theme ``paper``.  The figure is of level
``"figure"`` because ``panels=True`` draws one small panel per unit.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.lines import DEFAULT_SAMPLE, LinesData
from pyxtviz.data.dynamics.lines import lines as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.draw.facets import grid_shape, small_multiples
from pyxtviz.draw.labels import end_label, start_label
from pyxtviz.draw.time_axis import format_time_axis, time_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import Canvas, open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.lines_mean": {
            "en": "mean of all units",
            "fr": "moyenne de toutes les unités",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="figure",
    question={
        "en": "Which paths do the units follow, and what is the mean by period?",
        "fr": "Quelles trajectoires suivent les unités, avec la moyenne par période ?",
    },
    summary="Trajectories of a sample of units, with the mean by period.",
    wave=0,
    gallery=(
        GalleryExample(
            "lines",
            "A sample of 14 units plus two highlighted and named ones (a highlighted unit is "
            "always drawn), and the mean of all 30 units (dashed).",
            ("growth",),
            {"sample": 14, "highlight": ["C03", "C17"]},
        ),
        GalleryExample(
            "lines_panels",
            "One small panel per unit, on shared axes.",
            ("growth",),
            {"sample": 8, "panels": True},
        ),
        GalleryExample(
            "lines_window",
            "The six most varying units over 2000-2010, in French.",
            ("growth",),
            {"units": "most_varying", "sample": 6, "time": (2000, 2010), "lang": "fr"},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    stata="xtline",
    aliases={"n_units": "sample"},
)


@register_kind("lines", SPEC)
def lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    mean: bool = True,
    panels: bool = False,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the trajectory of each unit of a reproducible sample.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 12).
        Called ``n_units`` before: that name still works.
    seed
        Seed of the sample.
    highlight
        Labels of up to three units drawn in colour and named at the end of their line; the
        others are grey.  A highlighted unit is always drawn.
    time
        Part of the calendar to draw: ``(start, end)``, either end ``None``, or a list of periods.
    mean
        Add the mean by period of all the units of the panel (not only of those drawn).
    panels
        One small panel per unit instead of superimposed lines.
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the lines are named directly.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.
    """
    with open_canvas(
        "lines",
        level="figure",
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
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        if panels:
            _draw_panels(canvas, panel, data, figsize is None)
        else:
            _draw_superimposed(canvas, panel, data, mean)
        return canvas.fig  # type: ignore[return-value]


def _draw_superimposed(
    canvas: Canvas, panel: ExtendedPanelLike, data: LinesData, mean: bool
) -> None:
    import matplotlib

    base = matplotlib.rcParams["lines.linewidth"]
    theme, calendar = canvas.theme, panel.calendar
    ax = canvas.fig.subplots()
    colours = canvas.colors[:3]
    marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
    for line in data.lines:
        positions, values = line.broken()
        x = time_values(calendar, positions)
        if line.code in marked:
            colour = colours[marked[line.code] % len(colours)]
            ax.plot(x, values, color=colour, linewidth=0.87 * base, zorder=3)
            end_label(ax, x, values, str(line.label), color=colour)
        else:
            ax.plot(x, values, color=theme.grey, linewidth=0.53 * base, alpha=0.55, zorder=2)
    if mean:
        x = time_values(calendar, data.mean_positions)
        ax.plot(
            x, data.mean_values, color=theme.ink, linewidth=0.93 * base, linestyle="--", zorder=4
        )
        start_label(
            ax,
            x,
            data.mean_values,
            label("viz.label.lines_mean", canvas.lang),
            color=theme.ink,
            bbox={"facecolor": theme.background, "edgecolor": "none", "alpha": 0.8, "pad": 1.5},
            zorder=5,
        )
    ax.set_xlabel(panel.time_name)
    ax.set_ylabel(data.variable)
    format_time_axis(ax, calendar)
    note = sample_note(
        data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
    )
    if note:
        corner_note(ax, note, color=theme.muted)


def _draw_panels(canvas: Canvas, panel: ExtendedPanelLike, data: LinesData, resize: bool) -> None:
    import matplotlib

    base = matplotlib.rcParams["lines.linewidth"]
    theme, calendar = canvas.theme, panel.calendar
    n = len(data.lines)
    if resize:
        rows, _ = grid_shape(n)
        cast("Figure", canvas.fig).set_size_inches(theme.width, 1.5 * rows + 0.6)
    axes, every = small_multiples(canvas.fig, n)
    for ax, line in zip(axes, data.lines, strict=True):
        positions, values = line.broken()
        ax.plot(
            time_values(calendar, positions),
            values,
            color=canvas.colors[0],
            linewidth=0.67 * base,
        )
        ax.set_title(str(line.label), fontsize="small", color=theme.muted)
    every[0].set_ylabel(data.variable)
    format_time_axis(every[0], calendar, max_ticks=3)
    note = sample_note(
        data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
    )
    if note:  # under the grid, where no panel has data
        canvas.fig.supxlabel(note, x=1.0, ha="right", fontsize="small", color=theme.muted)


__all__ = ["lines"]
