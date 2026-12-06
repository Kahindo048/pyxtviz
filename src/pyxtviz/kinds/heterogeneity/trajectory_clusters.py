"""``trajectory_clusters``: the main kinds of trajectories.

One small panel per cluster of units (k-means on the trajectories, standardised by default so that
the clusters are shapes: rising, falling, humped, flat), the largest first, all on the same vertical
scale.  In each, a sample of its units as thin lines and the mean trajectory of the cluster as a
thick one; the title gives the number of units.  Clusters are always found, whether or not the units
form groups: read them as a way of looking at the trajectories, not as a finding.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.trajectory_clusters import trajectory_clusters as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.tc_panel": {
            "en": "Cluster {j}: {n} units ({share:.0f} %)",
            "fr": "Groupe {j} : {n} unités ({share:.0f} %)",
        },
        "viz.label.tc_y_shape": {
            "en": "{name} (standard deviations)",
            "fr": "{name} (écarts-types)",
        },
        "viz.label.tc_note": {
            "en": "thick: mean trajectory; thin: some of the units; {n} of {total} units "
            "clustered, {filled} with holes filled by interpolation",
            "fr": "épais : trajectoire moyenne ; fins : quelques unités ; {n} unités sur {total} "
            "classées, dont {filled} aux trous comblés par interpolation",
        },
        "viz.label.tc_title": {
            "en": "Kinds of trajectories of {name}",
            "fr": "Types de trajectoires de {name}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="figure",
    question={
        "en": "What kinds of trajectories are there (k-means clusters)?",
        "fr": "Quels grands types de trajectoires existent ?",
    },
    summary="The units grouped by the shape of their trajectory, one panel per group.",
    wave=3,
    gallery=(
        GalleryExample(
            "trajectory_clusters",
            "Three kinds of growth trajectories among the countries, the mean of each in bold.",
            ("growth",),
            {"k": 3},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("trajectory_clusters", SPEC)
def trajectory_clusters(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 3,
    shape: bool = True,
    init_seed: int = 0,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the clusters of trajectories, one panel each.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    k
        Clusters, from 2 to 8 (default 3).
    shape
        Standardise each trajectory first, so that shapes are compared (default ``True``).
    init_seed
        Seed of the starts of k-means and of the sample of units drawn (default 0).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per cluster.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the panels are named.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``k`` is not from 2 to 8, or too few units are observed in half of the periods.
    """
    with open_canvas(
        "trajectory_clusters",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(
            panel, variable, k=k, shape=shape, init_seed=init_seed, time=time, lang=canvas.lang
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        rows, columns = grid_shape(data.k, max_columns=3)
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 2.0 * rows + 0.9)
            )
        axes = np.atleast_1d(
            fig.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)
        ).ravel()
        x = time_axis_values(calendar, data.positions)
        for j in range(data.k):
            ax = axes[j]
            colour = canvas.colors[j % len(canvas.colors)]
            for line in data.members[j]:
                ax.plot(x, line, color=colour, linewidth=0.7, alpha=0.35, zorder=2)
            ax.plot(x, data.centroid[j], color=colour, linewidth=2.4, zorder=4)
            ax.set_title(
                label(
                    "viz.label.tc_panel",
                    canvas.lang,
                    j=j + 1,
                    n=int(data.size[j]),
                    share=100 * data.size[j] / data.n_units,
                ),
                fontsize="small",
            )
            format_time_axis(ax, calendar, max_ticks=3)
            ax.label_outer()
        for ax in axes[data.k :]:
            ax.set_axis_off()
        fig.supylabel(
            label("viz.label.tc_y_shape", canvas.lang, name=data.variable)
            if data.shape
            else data.variable,
            fontsize="small",
        )
        canvas.default_title = (
            label("viz.label.tc_title", canvas.lang, name=data.variable)
            + "\n"
            + label(
                "viz.label.tc_note",
                canvas.lang,
                n=data.n_units,
                total=data.n_total,
                filled=data.n_filled,
            )
        )
        return fig


__all__ = ["trajectory_clusters"]
