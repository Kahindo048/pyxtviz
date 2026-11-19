"""``treemap_share``: the weight of each unit, or group, in the total of one period.

A treemap: the square is the total of the variable in the period and each unit is a rectangle whose
area is its share of the total (the largest first, at the top left).  With ``by`` the units are
gathered by group (a region, a sector): each group is a block of its own colour and the units of a
group are laid out inside it.  The largest units are named in their rectangle when it is big
enough; the smallest of each block are gathered in one rectangle, "others".
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.patches import Patch, Rectangle
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.treemap_share import treemap_share as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: Smallest share of the square a rectangle needs to be named.
_NAMED_FROM = 0.012

register_messages(
    "viz",
    {
        "viz.label.tm_others": {"en": "others", "fr": "autres"},
        "viz.label.tm_note": {
            "en": "area = share of the total of {total:.4g} in {period}; {n} units",
            "fr": "surface = part du total de {total:.4g} en {period} ; {n} unités",
        },
        "viz.label.tm_title": {
            "en": "Share of each unit in the total of {name}",
            "fr": "Part de chaque unité dans le total de {name}",
        },
        "viz.label.tm_title_by": {
            "en": "Share of each unit in the total of {name}, by {by}",
            "fr": "Part de chaque unité dans le total de {name}, selon {by}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "How much do the units or groups weigh in the total in a period (treemap)?",
        "fr": "Quel poids pèsent les unités ou les groupes dans le total à une période (treemap) ?",
    },
    summary="A treemap of the share of each unit, grouped by a column, in one period.",
    wave=3,
    gallery=(
        GalleryExample(
            "treemap_share",
            "The share of each country in the output of the last year, by region.",
            ("output",),
            {"by": "region"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("treemap_share", SPEC)
def treemap_share(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    period: Any = None,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the share of each unit in the total of one period as a treemap.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    by
        Optional column that defines groups (constant within each unit): each group is a block.
    period
        The period, as a value of the time variable; default: the last period of the window with a
        value.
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
        Name of a palette, a list of colours or a ``Palette``; one colour per group.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the groups (drawn with ``by`` only).

    Returns
    -------
    matplotlib.axes.Axes
        The axes the treemap is drawn on.

    Raises
    ------
    VizError
        If the variable has negative values or a zero total in the period, or ``by`` varies within
        a unit.
    """
    with open_canvas(
        "treemap_share",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, by=by, period=period, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width * 0.9, theme_in_use.panel_height * 1.4
            )
        n_groups = len(data.group_labels)
        colours = group_colors(
            n_groups, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        if data.by is None:
            colours = (canvas.colors[0],)
        for (x, y, w, h), name, g, share in zip(
            data.rectangles, data.names, data.group, data.share, strict=True
        ):
            axes.add_patch(
                Rectangle(
                    (x, y),
                    w,
                    h,
                    facecolor=colours[int(g)],
                    edgecolor=theme_in_use.background,
                    linewidth=1.2,
                    alpha=0.9 if name is not None else 0.55,
                    zorder=3,
                    hatch=canvas.hatch(int(g)) or None,
                )
            )
            if share >= _NAMED_FROM and w * h > 0:
                text = label("viz.label.tm_others", canvas.lang) if name is None else str(name)
                axes.text(
                    x + w / 2,
                    y + h / 2,
                    f"{text}\n{100 * share:.0f} %" if share >= 0.03 else text,
                    ha="center",
                    va="center",
                    fontsize="small" if share >= 0.03 else "x-small",
                    color=theme_in_use.background,
                    zorder=4,
                    fontweight="bold",
                )
        axes.set_xlim(0, 1)
        axes.set_ylim(1, 0)
        axes.set_aspect("auto")
        axes.axis("off")
        if data.by is not None:
            names = group_names(data.group_labels, data.group_pooled, canvas.lang)
            axes.legend(
                handles=[
                    Patch(facecolor=c, label=f"{n} ({100 * s:.0f} %)")
                    for c, n, s in zip(colours, names, data.group_share, strict=True)
                ],
                frameon=False,
                loc="upper left",
                bbox_to_anchor=(1.0, 1.0),
            )
        axes.text(
            0.5,
            -0.02,
            label(
                "viz.label.tm_note",
                canvas.lang,
                total=data.total,
                period=calendar.labels([data.position])[0],
                n=data.n_units,
            ),
            transform=axes.transAxes,
            ha="center",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = (
            label("viz.label.tm_title_by", canvas.lang, name=data.variable, by=data.by)
            if data.by
            else label("viz.label.tm_title", canvas.lang, name=data.variable)
        )
        return axes


__all__ = ["treemap_share"]
