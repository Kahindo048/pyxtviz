"""``density_compare``: has a distribution changed between two periods, or differs between groups.

The density of the variable in each group (up to four) as a filled curve, with a dotted line at the
median.  For two groups, the note gives the *overlap*: the share of the area the two curves have in
common (100 % for the same distribution).  ``by`` is a column of the panel, or the time variable to
compare periods.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.density_compare import density_compare as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.dc_y": {"en": "Density", "fr": "Densité"},
        "viz.label.dc_note": {
            "en": "dotted: medians; overlap of the two densities {overlap:.0f} %",
            "fr": "pointillés : médianes ; recouvrement des deux densités {overlap:.0f} %",
        },
        "viz.label.dc_note_many": {"en": "dotted: medians", "fr": "pointillés : médianes"},
        "viz.label.dc_title": {
            "en": "{name} by {by}: density",
            "fr": "{name} selon {by} : densité",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "Has a distribution changed between two periods or two groups (overlaid densities)?",
        "fr": "Une distribution a-t-elle changé entre deux périodes ou deux groupes (densités "
        "superposées) ?",
    },
    summary="The density of the variable in each of a few groups, with their medians.",
    wave=3,
    gallery=(
        GalleryExample(
            "density_compare",
            "The density of growth in each region, with the median of each.",
            ("growth",),
            {"by": "region"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("density_compare", SPEC)
def density_compare(
    panel: ExtendedPanelLike,
    variable: str | None = None,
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
    """Draw the density of a variable in each of a few groups.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    by
        Required: the column that defines the groups, or the time variable to compare periods
        (with ``time`` to keep the periods to compare).  More than four groups are not told apart.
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
        ``False`` removes the key of the groups.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the densities are drawn on.

    Raises
    ------
    VizError
        If ``by`` is not given.
    """
    import matplotlib

    with open_canvas(
        "density_compare",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, by=by, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        m = len(data.labels)
        colours = group_colors(
            m, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        names = group_names(data.labels, data.pooled, canvas.lang)
        for g in range(m):
            axes.fill_between(data.grid, 0, data.density[g], color=colours[g], alpha=0.3, zorder=2)
            axes.plot(data.grid, data.density[g], color=colours[g], linewidth=1.1 * base, zorder=3)
            axes.axvline(
                data.median[g], color=colours[g], linewidth=0.9 * base, linestyle=":", zorder=3
            )
        axes.set_ylim(bottom=0)
        axes.set_xlim(float(data.grid[0]), float(data.grid[-1]))
        axes.set_xlabel(data.variable)
        axes.set_ylabel(label("viz.label.dc_y", canvas.lang))
        axes.legend(
            handles=[
                Patch(facecolor=c, alpha=0.6, label=n) for c, n in zip(colours, names, strict=True)
            ],
            frameon=False,
            loc="upper right",
        )
        note = (
            label("viz.label.dc_note", canvas.lang, overlap=100 * data.overlap)
            if data.overlap is not None
            else label("viz.label.dc_note_many", canvas.lang)
        )
        axes.text(
            0.99,
            -0.2,
            note,
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.dc_title", canvas.lang, name=data.variable, by=data.by
        )
        return axes


__all__ = ["density_compare"]
