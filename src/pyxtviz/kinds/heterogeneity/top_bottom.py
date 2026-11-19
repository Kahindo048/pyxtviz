"""``top_bottom``: the units at the head and at the tail, period after period.

A table with one column per period: at the top the units with the highest value (rank 1 first), at
the bottom the units with the lowest (rank 1 is the lowest, last), each with its value.  A unit that
comes back in several periods is written in its own colour (the most persistent ones, up to
eight): the leaders and the laggards that stay.  A column that changes names often is a ranking
that moves.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.top_bottom import top_bottom as compute
from pyxtviz.draw.groups import MAX_COLOURED
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.tb_top": {"en": "highest", "fr": "plus hautes"},
        "viz.label.tb_bottom": {"en": "lowest", "fr": "plus basses"},
        "viz.label.tb_note": {
            "en": "coloured: units that come back in at least two of the {m} periods",
            "fr": "en couleur : unités qui reviennent dans au moins deux des {m} périodes",
        },
        "viz.label.tb_title": {
            "en": "Head and tail of {name}",
            "fr": "Têtes et queues de {name}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "Which units are at the head and at the tail, period by period?",
        "fr": "Quelles sont les unités de tête et de queue, période par période ?",
    },
    summary="A table of the n highest and n lowest units in each of a few periods.",
    wave=2,
    gallery=(
        GalleryExample(
            "top_bottom",
            "The five countries with the highest and the lowest output in eight years.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("top_bottom", SPEC)
def top_bottom(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = 5,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the units with the highest and the lowest values in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units at the head and at the tail, from 1 to 20 (default 5).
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
        Name of a palette, a list of colours or a ``Palette``; one colour per persistent unit.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note explains the colours.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the table is drawn on.

    Raises
    ------
    VizError
        If ``n`` is not from 1 to 20, or no period has ``2 * n`` units.
    """
    with open_canvas(
        "top_bottom",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, n=n, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        m = data.positions.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.4 + 0.3 * (2 * data.n + 1))
            )
        persistent = np.argsort(-data.appearances, kind="stable")[
            : min(MAX_COLOURED, len(canvas.colors))
        ]
        colour_of = {
            int(u): canvas.colors[i] for i, u in enumerate(persistent) if data.appearances[u] >= 2
        }
        # row r of the table: 0..n-1 the head (rank 1 first), n is a gap, then the tail
        for codes, values, offset in (
            (data.top_code, data.top_value, 0),
            (data.bottom_code[::-1], data.bottom_value[::-1], data.n + 1),
        ):
            for j in range(m):
                for r in range(data.n):
                    unit = int(codes[r, j])
                    colour = colour_of.get(unit, theme_in_use.muted)
                    axes.text(
                        j,
                        offset + r,
                        f"{data.unit_labels[unit]}  {values[r, j]:.3g}",
                        ha="center",
                        va="center",
                        fontsize="small",
                        color=colour,
                        fontweight="bold" if unit in colour_of else "normal",
                    )
        axes.axhline(data.n, color=theme_in_use.grid, linewidth=0.8)
        axes.set_xlim(-0.6, m - 0.4)
        axes.set_ylim(2 * data.n + 0.5, -0.8)
        axes.set_xticks(range(m), calendar.labels(data.positions))
        axes.xaxis.tick_top()
        axes.set_yticks(
            [(data.n - 1) / 2, data.n + 1 + (data.n - 1) / 2],
            [label("viz.label.tb_top", canvas.lang), label("viz.label.tb_bottom", canvas.lang)],
            rotation=90,
            va="center",
        )
        axes.tick_params(length=0)
        axes.grid(False)
        for spine in axes.spines.values():
            spine.set_visible(False)
        axes.text(
            0.99,
            -0.04,
            label("viz.label.tb_note", canvas.lang, m=m),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.tb_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["top_bottom"]
