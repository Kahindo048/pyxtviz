"""``unit_card``: the card of one unit.

Three small panels about one unit of the panel.  Left, its trajectory of the variable (a thick
line) over the quartiles of all the units (the grey band and its median).  Middle, where its mean
stands among the means of all the units (a histogram, the unit marked, and the share of the units
below it).  Right, its gaps: for each variable, the share of the periods between its first and its
last observation in which the variable has no value.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.unit_card import unit_card as compute
from pyxtviz.draw.bands import draw_band
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.card_trajectory": {"en": "Trajectory", "fr": "Trajectoire"},
        "viz.label.card_position": {
            "en": "Among the units: {pct:.0f} % below",
            "fr": "Parmi les unités : {pct:.0f} % en dessous",
        },
        "viz.label.card_gaps": {
            "en": "Gaps over {span} periods",
            "fr": "Trous sur {span} périodes",
        },
        "viz.label.card_median": {"en": "median of the units", "fr": "médiane des unités"},
        "viz.label.card_units": {"en": "Units", "fr": "Unités"},
        "viz.label.card_share": {"en": "Periods missing (%)", "fr": "Périodes manquantes (%)"},
        "viz.label.card_title": {
            "en": "Unit {unit}: {name}",
            "fr": "Unité {unit} : {name}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="figure",
    question={
        "en": "What does one unit look like: trajectory, place among the others, gaps?",
        "fr": "À quoi ressemble une unité : trajectoire, position dans la distribution, valeurs "
        "manquantes ?",
    },
    summary="The card of one unit: its trajectory, its place among the units and its gaps.",
    wave=3,
    gallery=(
        GalleryExample(
            "unit_card",
            "The card of country C03: growth over the quartiles of all, its place and its gaps.",
            ("growth",),
            {"unit": "C03"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("unit_card", SPEC)
def unit_card(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    unit: Any = None,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the card of one unit: trajectory, position among the units and gaps.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    unit
        Required: the label of the unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colours are the unit and
        the rest of the panel.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the panels are named.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``unit`` is not given or not in the panel, or has no value in the window.
    """
    import matplotlib

    with open_canvas(
        "unit_card",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, unit=unit, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        k = len(data.missing_names)
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width * 1.25, max(theme_in_use.panel_height, 1.6 + 0.22 * k)
            )
        base = matplotlib.rcParams["lines.linewidth"]
        mine, rest = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        left, middle, right = fig.subplots(
            1, 3, gridspec_kw={"width_ratios": [2.0, 1.2, 1.4], "wspace": 0.45}
        )
        # the trajectory over the quartiles of everyone
        x_band = time_axis_values(calendar, data.band_positions)
        draw_band(left, x_band, data.q1, data.q3, color=theme_in_use.grey, alpha=0.4, zorder=1.5)
        left.plot(
            x_band,
            data.median,
            color=theme_in_use.muted,
            linewidth=0.9 * base,
            linestyle="--",
            zorder=2,
        )
        x_own = time_axis_values(calendar, data.positions)
        left.plot(
            x_own, data.values, color=mine, linewidth=1.8 * base, marker="o", markersize=3, zorder=4
        )
        format_time_axis(left, calendar, max_ticks=4)
        left.set_ylabel(data.variable)
        wrap_to_axes(
            left.set_title(
                label("viz.label.card_trajectory", canvas.lang),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            left,
        )
        # the place among the units
        middle.bar(
            data.edges[:-1],
            data.counts,
            width=np.diff(data.edges),
            align="edge",
            color=rest,
            alpha=0.6,
            edgecolor=theme_in_use.background,
            linewidth=0.4,
            zorder=3,
        )
        middle.axvline(data.mean, color=mine, linewidth=2.0 * base, zorder=4)
        middle.set_xlabel(data.variable)
        middle.set_ylabel(label("viz.label.card_units", canvas.lang))
        wrap_to_axes(
            middle.set_title(
                label("viz.label.card_position", canvas.lang, pct=100 * data.percentile),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            middle,
        )
        # the gaps
        rows = np.arange(k)
        right.barh(rows, 100 * data.missing_share, height=0.65, color=mine, zorder=3)
        right.set_yticks(rows, list(data.missing_names), fontsize="x-small" if k > 8 else None)
        right.set_ylim(k - 0.5, -0.5)
        right.set_xlim(0, 100)
        right.grid(axis="y", visible=False)
        wrap_to_axes(right.set_xlabel(label("viz.label.card_share", canvas.lang)), right)
        wrap_to_axes(
            right.set_title(
                label("viz.label.card_gaps", canvas.lang, span=data.span),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            right,
        )
        canvas.default_title = label(
            "viz.label.card_title", canvas.lang, unit=data.unit, name=data.variable
        )
        return fig


__all__ = ["unit_card"]
