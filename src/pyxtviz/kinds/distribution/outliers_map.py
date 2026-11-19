"""``outliers_map``: which observations are unusual for their own unit.

A map of the units that have flagged observations (rows, the most flagged first) by period
(columns).  Each cell is grey when the observation is scored and within the threshold, blue when
it is unusually low for its unit, vermilion when it is unusually high, and empty when it is missing
or its unit has too few values to be scored.  An observation is flagged when its modified z-score,
from the median and the median absolute deviation of its unit, exceeds the threshold.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.outliers_map import outliers_map as compute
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
        "viz.label.om_row": {"en": "{unit} ({n})", "fr": "{unit} ({n})"},
        "viz.label.om_high": {"en": "unusually high", "fr": "inhabituellement haute"},
        "viz.label.om_low": {"en": "unusually low", "fr": "inhabituellement basse"},
        "viz.label.om_usual": {"en": "usual", "fr": "habituelle"},
        "viz.label.om_units": {
            "en": "Units, most flagged first",
            "fr": "Unités, les plus signalées d'abord",
        },
        "viz.label.om_note": {
            "en": "{flagged} of {scored} observations flagged, in {units} of {n} units",
            "fr": "{flagged} observations signalées sur {scored}, dans {units} unités sur {n}",
        },
        "viz.label.om_none": {
            "en": "No observation of {name} is more than {threshold:g} robust deviations from the "
            "median of its unit",
            "fr": "Aucune observation de {name} n'est à plus de {threshold:g} écarts robustes de "
            "la médiane de son unité",
        },
        "viz.label.om_title": {
            "en": "{name}: unusual observations within units",
            "fr": "{name} : observations inhabituelles au sein des unités",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "Which observations are unusual within their unit?",
        "fr": "Quelles observations sont atypiques au sein de leur unité ?",
    },
    summary="Map of the observations far from the median of their unit, units by periods.",
    wave=2,
    gallery=(
        GalleryExample(
            "outliers_map",
            "The observations of growth that are far from the median of their country.",
            ("growth",),
            {"threshold": 2.5},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("within_outliers",),
)


@register_kind("outliers_map", SPEC)
def outliers_map(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    threshold: float = 3.5,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the observations that are far from the median of their unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column; when omitted, the first numeric variable that changes over time.
    threshold
        Absolute modified z-score above which an observation is flagged (default 3.5, the usual
        choice).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
        The scores are computed on the whole history of each unit.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the low
        and the high observations.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the colours.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``threshold`` is not a positive number.
    """
    with open_canvas(
        "outliers_map",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, threshold=threshold, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.labels.size
        canvas.default_title = label("viz.label.om_title", canvas.lang, name=data.variable)
        if k == 0:
            axes.set_axis_off()
            axes.text(
                0.5,
                0.5,
                label(
                    "viz.label.om_none", canvas.lang, name=data.variable, threshold=data.threshold
                ),
                ha="center",
                va="center",
                transform=axes.transAxes,
                color=theme_in_use.muted,
                wrap=True,
            )
            return axes
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(0.8 * theme_in_use.panel_height, 1.9 + 0.2 * k)
            )
        low_colour, high_colour = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        classes = np.where(
            np.isnan(data.score), np.nan, np.where(data.flagged, np.sign(data.score), 0.0)
        )
        cmap = ListedColormap([low_colour, theme_in_use.grid, high_colour])
        draw_heat(axes, classes, cmap=cmap, vmin=-1.0, vmax=1.0, how="max")
        axes.grid(False)
        axes.set_yticks(
            range(k),
            [
                label("viz.label.om_row", canvas.lang, unit=unit, n=int(n))
                for unit, n in zip(data.labels, data.n_flagged, strict=True)
            ],
            fontsize="x-small" if k > 24 else None,
        )
        n_periods = data.positions.size
        ticks = np.arange(0, n_periods, max(1, -(-n_periods // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.om_units", canvas.lang))
        canvas.default_title += "\n" + label(
            "viz.label.om_note",
            canvas.lang,
            flagged=data.n_flagged_total,
            scored=data.n_scored,
            units=data.n_units_flagged,
            n=data.n_units,
        )
        handles = [
            Patch(facecolor=high_colour, label=label("viz.label.om_high", canvas.lang)),
            Patch(facecolor=low_colour, label=label("viz.label.om_low", canvas.lang)),
            Patch(
                facecolor=theme_in_use.grid,
                edgecolor=theme_in_use.muted,
                label=label("viz.label.om_usual", canvas.lang),
            ),
        ]
        legend_below(axes, handles)
        return axes


__all__ = ["outliers_map"]
