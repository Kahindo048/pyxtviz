"""``participation``: who is observed, and when; the units sorted by pattern of presence.

Moved from ``pyxtpanel`` (its ``plot(kind="participation")``): same name, same arguments, same
look under the theme ``paper``.  One panel, so the figure is of level ``"axes"``: it returns the
``Axes`` and draws on yours when you give ``ax=``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.participation import participation as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.part_units": {"en": "Units", "fr": "Unités"},
        "viz.label.part_summary": {
            "en": "{patterns} patterns, {share:.0f} % of the cells observed",
            "fr": "{patterns} motifs, {share:.0f} % des cellules observées",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "Who is observed, and when? The units sorted by pattern of presence.",
        "fr": "Qui est observé, et quand ? Les unités triées par motif de présence.",
    },
    summary="Map of the periods in which each unit is observed, sorted by pattern.",
    wave=0,
    gallery=(
        GalleryExample(
            "participation",
            "Who is observed, and when: one row per unit, sorted by pattern of presence.",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("xtdescribe",),
    stata="xtdescribe",
)


@register_kind("participation", SPEC)
def participation(
    panel: ExtendedPanelLike,
    *,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw a cell for each (unit, period) observed, with units grouped by participation pattern.

    Parameters
    ----------
    panel
        The declared panel.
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
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the map has no legend.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.
    """
    from matplotlib.colors import ListedColormap

    with open_canvas(
        "participation",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, 1.0625 * theme_in_use.panel_height
            )
        axes.imshow(
            data.present,
            aspect="auto",
            interpolation="nearest",
            cmap=ListedColormap([theme_in_use.grid, canvas.colors[0]]),
            vmin=0,
            vmax=1,
        )
        ticks = np.arange(0, data.positions.size, max(1, -(-data.positions.size // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.grid(False)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.part_units", canvas.lang))
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.part_summary",
                canvas.lang,
                patterns=data.n_patterns,
                share=100.0 * data.share_observed,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        return axes


__all__ = ["participation"]
