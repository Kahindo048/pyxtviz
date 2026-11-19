"""``bump_rank``: how the rank of the units changes over time (bump chart).

In each period the units are ranked by the variable (1 at the top is the highest value) and each
unit followed is a line that goes up and down with its rank.  Lines that cross are units that swap
places.  By default the eight units with the best average rank are followed; units named in
``bold`` are drawn thicker and always followed.  A unit that is not observed in a period has
a break in its line there.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.bump_rank import DEFAULT_UNITS
from pyxtviz.data.dynamics.bump_rank import bump_rank as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.labels import end_labels
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.br_y": {"en": "Rank", "fr": "Rang"},
        "viz.label.br_note": {
            "en": "{shown} units with the best average rank; rank 1 = {first}; up to {max} units "
            "ranked in a period",
            "fr": "{shown} unités au meilleur rang moyen ; rang 1 = {first} ; jusqu'à {max} unités "
            "classées dans une période",
        },
        "viz.label.br_highest": {"en": "the highest value", "fr": "la valeur la plus haute"},
        "viz.label.br_lowest": {"en": "the lowest value", "fr": "la valeur la plus basse"},
        "viz.label.br_title": {
            "en": "Rank of the units by {name}",
            "fr": "Rang des unités selon {name}",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "How do the ranks of the units change over time (bump chart)?",
        "fr": "Comment les rangs des unités évoluent-ils dans le temps ?",
    },
    summary="The rank of each of a few units in each period, as lines that cross.",
    wave=2,
    gallery=(
        GalleryExample(
            "bump_rank",
            "The rank of the eight countries with the best average rank for output, year by year.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("bump_rank", SPEC)
def bump_rank(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = DEFAULT_UNITS,
    ascending: bool = False,
    follow: Sequence[Any] | None = None,
    bold: Sequence[Any] = (),
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the rank of some units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units followed, from 2 to 30 (default 8): the ones with the best average rank.
    ascending
        Rank the lowest value first (default: the highest).
    follow
        A list of unit labels to follow instead of the best ``n``.
    bold
        Labels of units to draw thicker (at most three; they are followed even if not best).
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
        Name of a palette, a list of colours or a ``Palette``; one colour per unit, in order.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the units are named at the end of their line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the ranks are drawn on.

    Raises
    ------
    VizError
        If ``n`` is not from 2 to 30 or fewer than two units can be ranked.
    """
    import matplotlib

    with open_canvas(
        "bump_rank",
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
            n=n,
            ascending=ascending,
            follow=follow,
            bold=bold,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.labels.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.6 + 0.3 * k)
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        colours = group_colors(
            k, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        thick = set(data.highlight.tolist())
        for row in thick:
            if colours[row] == theme_in_use.grey:
                colours = (*colours[:row], theme_in_use.ink, *colours[row + 1 :])
        for row in range(k):
            axes.plot(
                x,
                data.rank[row],
                color=colours[row],
                linewidth=(2.0 if row in thick else 1.1) * base,
                marker="o",
                markersize=4 if row in bold else 3,
                zorder=4 if row in bold else 3,
            )
        axes.set_ylim(float(np.nanmax(data.rank)) + 0.7, 0.3)  # rank 1 on top
        axes.yaxis.set_major_locator(MaxNLocator(integer=True))
        axes.set_ylabel(label("viz.label.br_y", canvas.lang))
        axes.set_xlabel(panel.time_name)
        format_time_axis(axes, calendar)
        end_labels(axes, x, list(data.rank), [str(u) for u in data.labels], colours)
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.br_note",
                canvas.lang,
                shown=k,
                first=label(
                    "viz.label.br_lowest" if data.ascending else "viz.label.br_highest",
                    canvas.lang,
                ),
                max=int(np.max(data.n_ranked)),
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.br_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["bump_rank"]
