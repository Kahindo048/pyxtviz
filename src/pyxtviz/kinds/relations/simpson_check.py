"""``simpson_check``: do the pooled slope and the within slope have the same sign.

On the left, the points of a sample of units, each with its own line (thin, in the colour of the
unit) and the line of all the rows together (thick, dashed).  On the right, the three slopes of
``y`` on ``x`` with their intervals: pooled (all the rows), between (the unit means) and within
(deviations from the unit means).  When the dashed line goes one way and the thin lines the other,
the pooled and the within slopes have opposite signs: Simpson's paradox.  The intervals are
ordinary least-squares ones, which treat the rows as independent: they show the size of the gap,
they are not a test.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.simpson_check import DEFAULT_SAMPLE
from pyxtviz.data.relations.simpson_check import simpson_check as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.points import point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.sc_pooled": {"en": "pooled", "fr": "poolée"},
        "viz.label.sc_between": {"en": "between", "fr": "entre unités"},
        "viz.label.sc_within": {"en": "within", "fr": "intra-unité"},
        "viz.label.sc_slope": {"en": "Slope", "fr": "Pente"},
        "viz.label.sc_left": {
            "en": "Points and lines of some units",
            "fr": "Points et droites de quelques unités",
        },
        "viz.label.sc_right": {
            "en": "Slopes and their intervals",
            "fr": "Pentes et leurs intervalles",
        },
        "viz.label.sc_same_sign": {
            "en": "same sign pooled and within",
            "fr": "même signe poolée et intra-unité",
        },
        "viz.label.sc_reversal": {
            "en": "opposite signs, Simpson's paradox",
            "fr": "signes opposés, paradoxe de Simpson",
        },
        "viz.label.sc_no_slope": {
            "en": "a slope cannot be computed",
            "fr": "une pente ne peut pas être calculée",
        },
        "viz.label.sc_title": {
            "en": "{y} on {x}: {verdict}",
            "fr": "{y} selon {x} : {verdict}",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "Do the pooled slope and the within slope have the same sign (Simpson's paradox)?",
        "fr": "La pente poolée et la pente within ont-elles le même signe (paradoxe de Simpson) ?",
    },
    summary="Points and lines of some units, and the pooled, between and within slopes.",
    wave=2,
    gallery=(
        GalleryExample(
            "simpson_check",
            "Growth on income: the lines of some countries and the three slopes.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("between", "within"),
)


@register_kind("simpson_check", SPEC)
def simpson_check(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the points and lines of some units and the pooled, between and within slopes.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    units
        ``None`` for a sample, or a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``: the units whose points are drawn (the slopes use every unit).
    sample
        Number of units to draw (default 12).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in the second colour and above (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the panels are named above them.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, or too few rows can be used.
    """
    import matplotlib

    with open_canvas(
        "simpson_check",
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
            cast("str", x),
            cast("str", y),
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, theme_in_use.panel_height * 1.05)
        left, right = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.7, 1.0], "wspace": 0.3})
        base = matplotlib.rcParams["lines.linewidth"]
        k = len(data.points_x)
        colours = group_colors(
            k, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        low = min(float(np.min(v)) for v in data.points_x)
        high = max(float(np.max(v)) for v in data.points_x)
        ends = np.array([low, high])
        for i in range(k):
            style = point_style(data.points_x[i].size)
            left.scatter(
                data.points_x[i],
                data.points_y[i],
                s=style.size,
                color=colours[i],
                alpha=0.7,
                edgecolor="none",
                zorder=3,
            )
            if np.isfinite(data.unit_slope[i]):
                left.plot(
                    ends,
                    data.unit_intercept[i] + data.unit_slope[i] * ends,
                    color=colours[i],
                    linewidth=0.8 * base,
                    zorder=3,
                )
        if np.isfinite(data.pooled.slope):
            left.plot(
                ends,
                data.pooled.intercept + data.pooled.slope * ends,
                color=theme_in_use.ink,
                linewidth=1.7 * base,
                linestyle="--",
                zorder=4,
            )
        left.set_xlabel(data.x_name)
        left.set_ylabel(data.y_name)
        left.set_title(
            label("viz.label.sc_left", canvas.lang),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            left.text(
                0.99,
                -0.22,
                note,
                transform=left.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        rows = np.arange(3)
        estimates = (data.pooled, data.between, data.within)
        names = [
            label(f"viz.label.sc_{part}", canvas.lang) for part in ("pooled", "between", "within")
        ]
        right.axvline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
        for row, estimate in zip(rows, estimates, strict=True):
            if np.isfinite(estimate.slope):
                lo, hi = estimate.interval()
                right.hlines(row, lo, hi, color=canvas.colors[0], linewidth=1.5 * base, zorder=3)
                right.scatter(
                    estimate.slope,
                    row,
                    s=40,
                    color=canvas.colors[0],
                    edgecolor=theme_in_use.background,
                    zorder=4,
                )
        right.set_yticks(rows, names)
        right.set_ylim(2.6, -0.6)
        right.grid(axis="y", visible=False)
        right.set_xlabel(label("viz.label.sc_slope", canvas.lang))
        wrap_to_axes(
            right.set_title(
                label("viz.label.sc_right", canvas.lang),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            right,
        )
        canvas.default_title = label(
            "viz.label.sc_title",
            canvas.lang,
            y=data.y_name,
            x=data.x_name,
            verdict=label(f"viz.label.sc_{data.verdict}", canvas.lang),
        )
        return fig


__all__ = ["simpson_check"]
