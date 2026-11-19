"""``unit_radar``: a few units compared on several variables at once.

A radar chart: one spoke per variable, one polygon per unit.  The distance from the centre is the
mean of the unit on that variable, scaled across all the units of the panel (0 is the smallest mean
of any unit, 1 the largest), so that variables in different units of measure share one scale.  A
big polygon is a unit that is high on everything; a lopsided one is a unit with a particular
profile.  Compare a handful of units (up to six): more is unreadable.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.unit_radar import DEFAULT_SAMPLE
from pyxtviz.data.heterogeneity.unit_radar import unit_radar as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure
    from matplotlib.projections.polar import PolarAxes

register_messages(
    "viz",
    {
        "viz.label.radar_note": {
            "en": "0 = the lowest unit of the panel, 1 = the highest, on each variable",
            "fr": "0 = l'unité la plus basse du panel, 1 = la plus haute, sur chaque variable",
        },
        "viz.label.radar_title": {
            "en": "Profile of {n} units over {k} variables",
            "fr": "Profil de {n} unités sur {k} variables",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="figure",
    question={
        "en": "How can a few units be compared on several variables (radar chart)?",
        "fr": "Comment comparer quelques unités sur plusieurs variables (radar) ?",
    },
    summary="One polygon per unit over one spoke per variable, scaled across all the units.",
    wave=3,
    gallery=(
        GalleryExample(
            "unit_radar",
            "Two countries compared on growth, income, wage and trade, scaled across the panel.",
            (["growth", "income", "wage", "trade"],),
            {"units": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("unit_radar", SPEC)
def unit_radar(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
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
    """Draw a radar chart of a few units over several variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Between 3 and 12 numeric variables; when omitted, the first numeric variables that change
        over time.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"`` (ranked by the first variable).
    sample
        Number of units to draw (default 4, at most 6).
    seed
        Seed of the random draw.
    highlight
        Labels of units to add to the units drawn (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per unit.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the units.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If fewer than 3 or more than 12 variables, more than 6 units, or a variable has the same
        mean in every unit.
    """
    with open_canvas(
        "unit_radar",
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
            variables,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        k = len(data.names)
        if figsize is None:
            side = max(theme_in_use.panel_height * 1.35, 3.6)
            fig.set_size_inches(max(theme_in_use.width * 0.85, side + 1.8), side + 0.6)
        axes = cast("PolarAxes", fig.add_subplot(1, 1, 1, projection="polar"))
        angles = np.linspace(0.0, 2.0 * np.pi, k, endpoint=False)
        closed = np.r_[angles, angles[:1]]
        axes.set_theta_offset(np.pi / 2)
        axes.set_theta_direction(-1)
        axes.set_ylim(0, 1)
        axes.set_yticks([0.25, 0.5, 0.75, 1.0], ["", "", "", ""])
        axes.set_xticks(angles, data.names)
        handles = []
        for i in range(data.labels.size):
            colour = canvas.colors[i % len(canvas.colors)]
            values = data.scaled[i]
            drawn = np.where(np.isfinite(values), values, 0.0)  # a missing spoke is drawn at 0
            ring = np.r_[drawn, drawn[:1]]
            axes.plot(closed, ring, color=colour, linewidth=1.8, zorder=3)
            axes.fill(closed, ring, color=colour, alpha=0.15, zorder=2)
            handles.append(Patch(facecolor=colour, alpha=0.7, label=str(data.labels[i])))
        if legend is not False:
            axes.legend(
                handles=handles, frameon=False, loc="upper left", bbox_to_anchor=(1.05, 1.0)
            )
        axes.text(
            0.5,
            -0.12,
            label("viz.label.radar_note", canvas.lang),
            transform=axes.transAxes,
            ha="center",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.radar_title", canvas.lang, n=data.labels.size, k=k)
        return fig


__all__ = ["unit_radar"]
