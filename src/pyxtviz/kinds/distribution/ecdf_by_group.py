"""``ecdf_by_group``: do two groups, or two periods, have the same distribution.

The share of the values that do not exceed ``x``, one curve per group.  Curves that lie on top of
each other describe the same distribution; a curve to the right of another has larger values; the
largest vertical gap between two curves is the Kolmogorov-Smirnov statistic, written when exactly
two groups are compared.  ``by`` is a column of the panel, or the time variable to compare periods.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.ecdf_by_group import ecdf_by_group as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import group_names, label, p_text

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ecdf_y": {"en": "Share of values up to x", "fr": "Part des valeurs jusqu'à x"},
        "viz.label.ecdf_ks": {
            "en": "largest gap between the two curves {d:.2f}, Kolmogorov-Smirnov p {p}",
            "fr": "écart maximal entre les deux courbes {d:.2f}, Kolmogorov-Smirnov p {p}",
        },
        "viz.label.ecdf_title": {
            "en": "{name} by {by}: distribution function",
            "fr": "{name} selon {by} : fonction de répartition",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "Do two groups or two periods have the same distribution (distribution functions)?",
        "fr": "Deux groupes ou deux périodes ont-ils la même distribution (fonctions de "
        "répartition) ?",
    },
    summary="The distribution function of the variable in each group of a column.",
    wave=2,
    gallery=(
        GalleryExample(
            "ecdf_by_group",
            "The distribution function of growth in each region.",
            ("growth",),
            {"by": "region"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("ecdf_by_group", SPEC)
def ecdf_by_group(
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
    """Draw the distribution function of a variable in each group.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    by
        Required: the column that defines the groups, or the time variable to compare periods
        (with ``time`` to keep two of them).  More than eight groups are not told apart.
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
        The axes the curves are drawn on.

    Raises
    ------
    VizError
        If ``by`` is not given.
    """
    import matplotlib

    with open_canvas(
        "ecdf_by_group",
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
            axes.step(
                data.x[g],
                data.cdf[g],
                where="post",
                color=colours[g],
                linewidth=1.1 * base,
                zorder=3,
            )
        axes.set_ylim(0, 1.02)
        axes.set_xlabel(data.variable)
        axes.set_ylabel(label("viz.label.ecdf_y", canvas.lang))
        axes.legend(  # swatches, as every legend of the package; removed when legend is False
            handles=[Patch(facecolor=c, label=n) for c, n in zip(colours, names, strict=True)],
            frameon=False,
            loc="lower right",
        )
        if data.ks_statistic is not None and data.ks_pvalue is not None:
            axes.text(
                0.99,
                -0.2,
                label(
                    "viz.label.ecdf_ks",
                    canvas.lang,
                    d=data.ks_statistic,
                    p=p_text(data.ks_pvalue),
                ),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        canvas.default_title = label(
            "viz.label.ecdf_title", canvas.lang, name=data.variable, by=data.by
        )
        return axes


__all__ = ["ecdf_by_group"]
