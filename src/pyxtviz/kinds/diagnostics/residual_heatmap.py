"""``residual_heatmap``: where the large residuals are, unit by period.

A map with one row per unit and one column per period, coloured by the residual on a scale
centred on 0 (blue below, vermilion above), the units in order of their largest absolute residual
(the largest at the top) unless ``sort="unit"``.  By default the residuals are in standard
deviations, and the note counts those beyond the threshold.  A horizontal band is a badly fitted
unit, a vertical one a period no model explains, and grey cells are not observed.  A map of more
than a thousand units is summarised in blocks of neighbouring rows, and the figure says so.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.residual_heatmap import DEFAULT_THRESHOLD
from pyxtviz.data.diagnostics.residual_heatmap import residual_heatmap as compute
from pyxtviz.draw.heat import draw_heat
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.rhm_units_size": {
            "en": "Units, the largest residual first",
            "fr": "Unités, le plus grand résidu d'abord",
        },
        "viz.label.rhm_units": {"en": "Units", "fr": "Unités"},
        "viz.label.rhm_bar": {"en": "{name} (standard deviations)", "fr": "{name} (écarts types)"},
        "viz.label.rhm_note": {
            "en": "{n} of {cells} residuals beyond {threshold:g} standard deviations, in "
            "{units} units",
            "fr": "{n} résidus sur {cells} au-delà de {threshold:g} écarts types, dans {units} "
            "unités",
        },
        "viz.label.rhm_note_raw": {
            "en": "{n} of {cells} residuals beyond {threshold:g} in absolute value, in "
            "{units} units",
            "fr": "{n} résidus sur {cells} au-delà de {threshold:g} en valeur absolue, dans "
            "{units} unités",
        },
        "viz.label.rhm_blocks": {
            "en": "each row is the mean of {n} neighbouring units",
            "fr": "chaque ligne est la moyenne de {n} unités voisines",
        },
        "viz.label.rhm_title": {
            "en": "Residuals {name}: every unit, every period",
            "fr": "Résidus {name} : chaque unité, chaque période",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Where are the large residuals in the grid of units and periods?",
        "fr": "Où sont les grands résidus dans la grille unités × périodes ?",
    },
    summary="A map of the residual of every unit (rows) and every period (columns).",
    wave=3,
    gallery=(
        GalleryExample(
            "residual_heatmap",
            "Growth of every country and year in standard deviations, standing in for residuals, "
            "the country with the largest value at the top; the note counts those beyond 3.",
            ("growth",),
            {"within": True},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("within",),
)

#: With this many units or fewer, each row is named at the side of the map.
_NAMED_UP_TO = 40


@register_kind("residual_heatmap", SPEC)
def residual_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = False,
    standardize: bool = True,
    threshold: float = DEFAULT_THRESHOLD,
    sort: str = "size",
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw a map of the residuals over the units and the periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals first (default ``False``).
    standardize
        Divide the residuals by their standard deviation (default ``True``).
    threshold
        Absolute size beyond which a residual is counted as large, above 0 (default 3).
    sort
        ``"size"`` (default: the unit with the largest absolute residual first) or ``"unit"`` (the
        order of the panel).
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
        A diverging palette for the scale (default blue to vermilion); other kinds are ignored.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``sort`` or ``threshold`` is invalid, the window holds no residual, or they are all the
        same.
    """
    with open_canvas(
        "residual_heatmap",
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
            within=within,
            standardize=standardize,
            threshold=threshold,
            sort=sort,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.05
            )
        limit = max(data.threshold, float(np.nanpercentile(np.abs(data.grid), 99.5)))
        image, reduced = draw_heat(
            axes,
            data.grid,
            cmap=canvas.diverging_cmap,
            vmin=-limit,
            vmax=limit,
            bad=theme_in_use.grid,
        )
        n = data.positions.size
        ticks = np.arange(0, n, max(1, -(-n // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.grid(False)
        axes.set_xlabel(panel.time_name)
        if data.n_units <= _NAMED_UP_TO:
            axes.set_yticks(range(data.n_units), [str(u) for u in data.labels], fontsize="x-small")
        else:
            axes.set_yticks([])
        axes.set_ylabel(
            label(
                "viz.label.rhm_units_size" if sort == "size" else "viz.label.rhm_units", canvas.lang
            )
        )
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.85, pad=0.02, fraction=0.04)
        bar.set_label(
            label("viz.label.rhm_bar", canvas.lang, name=data.variable)
            if data.standardize
            else data.variable
        )
        bar.outline.set_visible(False)
        notes = [
            label(
                "viz.label.rhm_note" if data.standardize else "viz.label.rhm_note_raw",
                canvas.lang,
                n=data.n_large,
                cells=data.n_cells,
                threshold=data.threshold,
                units=data.n_units_large,
            )
        ]
        if reduced.row_block > 1:
            notes.append(label("viz.label.rhm_blocks", canvas.lang, n=reduced.row_block))
        wrap_to_axes(
            axes.annotate(
                "; ".join(notes),
                xy=(0.0, 0.0),
                xycoords="axes fraction",
                xytext=(0, -42),
                textcoords="offset points",
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            axes,
        )
        canvas.default_title = label("viz.label.rhm_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["residual_heatmap"]
