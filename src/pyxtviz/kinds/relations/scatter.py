"""``scatter``: between-units and within-units scatter plots of x and y.

Moved from ``pyxtpanel`` (its ``plot(kind="scatter")``): same name, same arguments, same look
under the theme ``paper``.  One panel or two, so the figure is of level ``"figure"``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.scatter import check_part
from pyxtviz.data.relations.scatter import scatter as compute
from pyxtviz.draw.points import draw_cloud, point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.scatter_between": {
            "en": "Between: unit means of {name}",
            "fr": "Entre : moyennes par unité de {name}",
        },
        "viz.label.scatter_within": {
            "en": "Within: deviations from the unit mean of {name}",
            "fr": "Intra : écarts à la moyenne de l'unité de {name}",
        },
        "viz.label.scatter_fit": {
            "en": "slope {slope:.3g}   n = {n}",
            "fr": "pente {slope:.3g}   n = {n}",
        },
        "viz.label.scatter_deviation": {"en": "{name} (dev.)", "fr": "{name} (écart)"},
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "Does the relation between x and y come from differences between units or "
        "from changes within units?",
        "fr": "La relation entre x et y vient-elle d'écarts entre unités ou au sein des unités ?",
    },
    summary="Between (unit means) and within (deviations) scatter plots of x and y.",
    wave=0,
    gallery=(
        GalleryExample(
            "scatter",
            "Income against growth: one point per unit between units, one per observation within.",
            ("income", "growth"),
            {},
        ),
        GalleryExample(
            "scatter_within",
            "Only the within panel: deviations from each unit's own means.",
            ("income", "growth"),
            {"part": "within"},
        ),
    ),
    options=("variables", "style"),
    relies_on=("between", "within"),
)


@register_kind("scatter", SPEC)
def scatter(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    part: Literal["between", "within", "both"] = "both",
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Scatter plot of ``y`` on ``x`` between units, within units, or both side by side.

    The between panel has one point per unit (the means over the rows where both variables are
    observed); the within panel has one point per observation (deviations from those means).
    Each panel carries its least-squares line and the slope and number of points, written on the
    figure instead of a legend.

    Parameters
    ----------
    panel
        The declared panel.
    x
        Name of the variable on the horizontal axis (a column or a Stata-style term).
    y
        Name of the variable on the vertical axis.
    part
        ``"between"``, ``"within"`` or ``"both"`` (default): the parts of the variation drawn.
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the fit is written on each panel.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``part`` is not ``"between"``, ``"within"`` or ``"both"``.
    """
    with open_canvas(
        "scatter",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        parts = check_part(part, canvas.lang)
        data = compute(panel, x, y, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        axes = fig.subplots(1, len(parts), squeeze=False).ravel()
        for ax, one in zip(axes, parts, strict=True):
            points = data.between if one == "between" else data.within
            colour = canvas.colors[0] if one == "between" else canvas.colors[1 % len(canvas.colors)]
            style = point_style(points.x.size)
            draw_cloud(
                ax,
                points.x,
                points.y,
                style,
                color=colour,
                edge=theme_in_use.background if not style.rasterized else "none",
            )
            if np.isfinite(points.slope):
                ends = np.array([np.min(points.x), np.max(points.x)])
                ax.plot(
                    ends,
                    points.intercept + points.slope * ends,
                    color=theme_in_use.ink,
                    linewidth=0.73 * _base_width(),
                    zorder=4,
                )
            wrap_to_axes(
                ax.set_title(
                    label(f"viz.label.scatter_{one}", canvas.lang, name=data.x_name),
                    color=theme_in_use.muted,
                ),
                ax,
            )
            ax.set_xlabel(
                data.x_name
                if one == "between"
                else label("viz.label.scatter_deviation", canvas.lang, name=data.x_name)
            )
            ax.set_ylabel(data.y_name)
            ax.text(
                0.02,
                0.97,
                label("viz.label.scatter_fit", canvas.lang, slope=points.slope, n=points.x.size),
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        return fig


def _base_width() -> float:
    import matplotlib

    return float(matplotlib.rcParams["lines.linewidth"])


__all__ = ["scatter"]
