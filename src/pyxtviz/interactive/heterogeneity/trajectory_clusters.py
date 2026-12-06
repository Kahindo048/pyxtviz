"""``trajectory_clusters``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.trajectory_clusters`: the computation is the same
(``pyxtviz.data.trajectory_clusters``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.trajectory_clusters import trajectory_clusters as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("trajectory_clusters")
def trajectory_clusters(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 3,
    shape: bool = True,
    init_seed: int = 0,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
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
    width, height
        Size in pixels (default: the size of the theme).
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
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``k`` is not from 2 to 8, or too few units are observed in half of the periods.
    """
    with open_scene(
        width=width,
        height=height,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as scene:
        data = compute(
            panel, variable, k=k, shape=shape, init_seed=init_seed, time=time, lang=scene.lang
        )
        calendar = panel.calendar
        rows, columns = grid_shape(data.k, max_columns=3)
        fig = scene.subplots(
            rows,
            columns,
            shared_xaxes="all",
            shared_yaxes="all",
            subplot_titles=[
                label(
                    "viz.label.tc_panel",
                    scene.lang,
                    j=j + 1,
                    n=int(data.size[j]),
                    share=100 * data.size[j] / data.n_units,
                )
                for j in range(data.k)
            ],
            horizontal_spacing=0.04,
            vertical_spacing=0.16 / rows,
        )
        scene.height_for_rows(round(2.0 * PIXELS_PER_INCH), extra=round(1.1 * PIXELS_PER_INCH))
        x = time_values(calendar, data.positions)
        for j in range(data.k):
            where = {"row": j // columns + 1, "col": j % columns + 1}
            colour = scene.colors[j % len(scene.colors)]
            xs, ys, who = join_lines((x, line, f"cluster {j + 1}") for line in data.members[j])
            fig.add_scatter(
                x=xs,
                y=ys,
                text=who,
                mode="lines",
                line={"color": colour, "width": 1},
                opacity=0.35,
                hovertemplate="<b>%{text}</b><br>%{x}<br>%{y:.4g}<extra></extra>",
                name="",
                showlegend=False,
                **where,
            )
            fig.add_scatter(
                x=x,
                y=data.centroid[j],
                mode="lines",
                line={"color": colour, "width": 3},
                name=f"cluster {j + 1}",
                hovertemplate="<b>%{fullData.name}</b> (centre)<br>%{x}<br>%{y:.4g}<extra></extra>",
                showlegend=False,
                **where,
            )
        for index in range(data.k, rows * columns):
            fig.update_xaxes(visible=False, row=index // columns + 1, col=index % columns + 1)
            fig.update_yaxes(visible=False, row=index // columns + 1, col=index % columns + 1)
        fig.update_yaxes(
            title_text=label("viz.label.tc_y_shape", scene.lang, name=data.variable)
            if data.shape
            else data.variable,
            row=(rows + 1) // 2,
            col=1,
        )
        scene.default_title = (
            label("viz.label.tc_title", scene.lang, name=data.variable)
            + "\n"
            + label(
                "viz.label.tc_note",
                scene.lang,
                n=data.n_units,
                total=data.n_total,
                filled=data.n_filled,
            )
        )
        return fig


__all__ = ["trajectory_clusters"]
