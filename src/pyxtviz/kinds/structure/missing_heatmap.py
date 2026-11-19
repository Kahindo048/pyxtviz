"""``missing_heatmap``: where are the values missing, by variable and by period or by unit.

A map with one row per variable.  With ``over="period"`` (default) a column is a period and a cell
is the share of that period's observations in which the variable is missing; with ``over="unit"``
a column is a unit, the most incomplete first, and a cell is the share of the unit's observations
in which the variable is missing.  A map of more than a thousand columns is summarised in blocks
of neighbouring columns.  Each row also carries the share of values missing in its variable.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.missing_heatmap import missing_heatmap as compute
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
        "viz.label.mh_colorbar": {"en": "Missing values (%)", "fr": "Valeurs manquantes (%)"},
        "viz.label.mh_units": {
            "en": "Units, the most incomplete first",
            "fr": "Unités, les plus incomplètes d'abord",
        },
        "viz.label.mh_row": {"en": "{name} ({pct:.0f} %)", "fr": "{name} ({pct:.0f} %)"},
        "viz.label.mh_title": {
            "en": "Missing values: {pct:.1f} % of the cells of {k} variables",
            "fr": "Valeurs manquantes : {pct:.1f} % des cellules de {k} variables",
        },
        "viz.label.mh_none": {
            "en": "No value is missing in these {k} variables",
            "fr": "Aucune valeur ne manque dans ces {k} variables",
        },
        "viz.label.mh_blocks": {
            "en": "each column is the mean of {n} {what}",
            "fr": "chaque colonne est la moyenne de {n} {what}",
        },
        "viz.label.mh_what_periods": {"en": "periods", "fr": "périodes"},
        "viz.label.mh_what_units": {"en": "units", "fr": "unités"},
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "Where are the values missing, by variable and by period or by unit?",
        "fr": "Où manquent les valeurs, par variable et par période ou par unité ?",
    },
    summary="Map of the share of missing values: variables by periods, or by units.",
    wave=1,
    gallery=(
        GalleryExample(
            "missing_heatmap",
            "Where the values are missing: one row per variable, one column per year.",
            (),
            {},
        ),
        GalleryExample(
            "missing_heatmap_units",
            "The same share, one column per unit, the most incomplete units first.",
            (),
            {"over": "unit"},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("missing_report",),
)

#: The most variables whose names are written at the side of the map before they get small.
_NAMED_SMALL = 15


@register_kind("missing_heatmap", SPEC)
def missing_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    over: Literal["period", "unit"] = "period",
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the share of missing values of each variable, by period or by unit.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).  A column that is not numeric cannot be examined.
    over
        ``"period"`` (default): a column per period; ``"unit"``: a column per unit, the most
        incomplete first.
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
        Accepted for uniformity; the colour bar is the key of the map.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``over`` is not ``"period"`` or ``"unit"``.
    """
    with open_canvas(
        "missing_heatmap",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variables, over=over, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = len(data.names)
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(0.6 * theme_in_use.panel_height, 1.5 + 0.28 * k)
            )
        cmap = LinearSegmentedColormap.from_list(
            "missing", [theme_in_use.background, canvas.colors[0]]
        )
        image, reduced = draw_heat(
            axes, data.share, cmap=cmap, vmin=0.0, vmax=1.0, bad=theme_in_use.grid
        )
        small = "x-small" if k > _NAMED_SMALL else None
        axes.set_yticks(
            range(k),
            [
                label("viz.label.mh_row", canvas.lang, name=name, pct=pct)
                for name, pct in zip(data.names, data.pct_missing, strict=True)
            ],
            fontsize=small,
        )
        axes.grid(False)
        n = data.n_columns
        if data.over == "period":
            assert data.positions is not None
            ticks = np.arange(0, n, max(1, -(-n // 8)))
            axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
            axes.set_xlabel(panel.time_name)
        else:
            assert data.labels is not None
            if n <= 40:
                axes.set_xticks(
                    range(n), [str(unit) for unit in data.labels], rotation=90, fontsize="x-small"
                )
            else:
                axes.set_xticks([])
            axes.set_xlabel(label("viz.label.mh_units", canvas.lang))
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.85, pad=0.02, fraction=0.04)
        bar.set_ticks([0.0, 0.5, 1.0], labels=["0", "50", "100"])
        bar.set_label(label("viz.label.mh_colorbar", canvas.lang))
        bar.outline.set_visible(False)
        if reduced.column_block > 1:
            what = (
                "viz.label.mh_what_periods" if data.over == "period" else "viz.label.mh_what_units"
            )
            axes.text(
                0.99,
                -0.16 if data.over == "period" else -0.08,
                label(
                    "viz.label.mh_blocks",
                    canvas.lang,
                    n=reduced.column_block,
                    what=label(what, canvas.lang),
                ),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        overall = float(np.mean(data.pct_missing))
        canvas.default_title = (
            label("viz.label.mh_title", canvas.lang, pct=overall, k=k)
            if data.any_missing
            else label("viz.label.mh_none", canvas.lang, k=k)
        )
        return axes


__all__ = ["missing_heatmap"]
