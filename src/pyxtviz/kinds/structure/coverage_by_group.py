"""``coverage_by_group``: how many units of each group are observed, period after period.

One line per group (a column of the panel: regions, sectors), named at its end, with a dotted
line at the number of units the group ever has.  A line that sinks below its dotted line is a group
that loses units; one that starts below it is a group that enters late.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.coverage_by_group import coverage_by_group as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.labels import end_labels
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cbg_y": {"en": "Units observed", "fr": "Unités observées"},
        "viz.label.cbg_note": {
            "en": "dotted: units of the group in the window",
            "fr": "pointillés : unités du groupe dans la fenêtre",
        },
        "viz.label.cbg_title": {
            "en": "Units observed by {by}",
            "fr": "Unités observées selon {by}",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "Does the number of units observed in a group change over time?",
        "fr": "Le nombre d'unités observées par groupe change-t-il dans le temps ?",
    },
    summary="Units observed in each period, one line per group of a column.",
    wave=2,
    gallery=(
        GalleryExample(
            "coverage_by_group",
            "Countries observed each year in each region.",
            (),
            {"by": "region"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("coverage_by_group", SPEC)
def coverage_by_group(
    panel: ExtendedPanelLike,
    *,
    by: str | None = None,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the units observed in each period, one line per group.

    Parameters
    ----------
    panel
        The declared panel.
    by
        Required: the column that defines the groups, constant within each unit.  More than eight
        groups are not told apart: the eight heaviest are kept and the others are gathered in one.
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
        Accepted for uniformity; the groups are named at the end of their line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If ``by`` is not given or varies within a unit.
    """
    import matplotlib

    with open_canvas(
        "coverage_by_group",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, by=by, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        m = data.observed.shape[0]
        colours = group_colors(
            m, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        names = group_names(data.labels, data.pooled, canvas.lang)
        for g in range(m):
            axes.plot(x, data.observed[g], color=colours[g], linewidth=1.1 * base, zorder=3)
            axes.axhline(
                data.n_units[g], color=colours[g], linewidth=0.7 * base, linestyle=":", zorder=2
            )
        axes.set_ylim(bottom=0)
        end_labels(axes, x, list(data.observed.astype(float)), names, colours)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.cbg_y", canvas.lang))
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label("viz.label.cbg_note", canvas.lang),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.cbg_title", canvas.lang, by=data.by)
        return axes


__all__ = ["coverage_by_group"]
