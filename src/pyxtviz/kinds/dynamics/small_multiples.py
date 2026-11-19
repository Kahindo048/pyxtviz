"""``small_multiples``: what does each unit do, one panel per unit on common axes.

A grid of small panels, one for each unit of a sample (16 by default), all on the same scale so that
the units can be compared at a glance.  Each panel shows the unit's trajectory over the dashed mean
of all the units, which is the reference.  Units named in ``highlight`` are drawn in colour.
This is Stata's ``xtline, byopts`` as its own figure; ``lines(panels=True)`` draws a plainer grid.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.small_multiples import DEFAULT_SAMPLE
from pyxtviz.data.dynamics.small_multiples import small_multiples as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.draw.facets import small_multiples as make_grid
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values, time_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.sm_mean": {
            "en": "dashed: mean of all units",
            "fr": "tireté : moyenne de toutes les unités",
        },
        "viz.label.sm_title": {
            "en": "{name}, one panel per unit",
            "fr": "{name}, un panneau par unité",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="figure",
    question={
        "en": "What does each unit do (one panel per unit, common axes)?",
        "fr": "Que fait chaque unité (un panneau par unité, axes communs) ?",
    },
    summary="One small panel per unit on common axes, over the mean of all the units.",
    wave=1,
    gallery=(
        GalleryExample(
            "small_multiples",
            "Sixteen countries, one panel each, on common axes over the dashed mean; two in "
            "colour, ordered by mean.",
            ("growth",),
            {"highlight": ["C03", "C17"], "sort": "mean"},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    stata="xtline, byopts",
    relies_on=("group_mean",),
)


@register_kind("small_multiples", SPEC)
def small_multiples(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    sort: Literal["unit", "mean"] = "unit",
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw one panel per unit of a sample, on common axes, over the mean of all the units.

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
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 16).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour (they are always drawn).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"unit"`` (the order of the panel, default) or ``"mean"`` (highest mean first).
    figsize
        ``(width, height)`` in inches (default: the width of the theme, 1.5 in per row).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note under the grid names the dashed line.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``sort`` is not ``"unit"`` or ``"mean"``, or another option is invalid.
    """
    import matplotlib

    with open_canvas(
        "small_multiples",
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
            sort=sort,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        n = len(data.lines)
        if figsize is None:
            rows, _ = grid_shape(n)
            fig.set_size_inches(theme_in_use.width, 1.5 * rows + 0.9)
        base = matplotlib.rcParams["lines.linewidth"]
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        axes, every = make_grid(fig, n)
        mean_x = time_axis_values(calendar, data.mean_positions)
        for ax, line in zip(axes, data.lines, strict=True):
            ax.plot(
                mean_x,
                data.mean_values,
                color=theme_in_use.grey,
                linewidth=0.7 * base,
                linestyle="--",
                zorder=2,
            )
            colour = (
                canvas.colors[(1 + marked[line.code]) % len(canvas.colors)]
                if line.code in marked
                else canvas.colors[0]
            )
            positions, values = line.broken()
            ax.plot(
                time_values(calendar, positions),
                values,
                color=colour,
                linewidth=0.9 * base,
                zorder=3,
            )
            ax.set_title(
                str(line.label),
                fontsize="small",
                color=colour if line.code in marked else theme_in_use.muted,
            )
        every[0].set_ylabel(data.variable)
        format_time_axis(every[0], calendar, max_ticks=3)
        notes = [label("viz.label.sm_mean", canvas.lang)]
        sampled = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sampled:
            notes.append(sampled)
        fig.supxlabel(
            "; ".join(notes), x=1.0, ha="right", fontsize="small", color=theme_in_use.muted
        )
        canvas.default_title = label("viz.label.sm_title", canvas.lang, name=data.variable)
        return fig


__all__ = ["small_multiples"]
