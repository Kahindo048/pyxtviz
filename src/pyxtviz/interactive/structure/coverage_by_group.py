"""``coverage_by_group``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.coverage_by_group`: the computation is the same
(``pyxtviz.data.coverage_by_group``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.coverage_by_group import coverage_by_group as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    HOVER,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("coverage_by_group")
def coverage_by_group(
    panel: ExtendedPanelLike,
    *,
    by: str | None = None,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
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
    width, height
        Size in pixels (default: the size of the theme).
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
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``by`` is not given or varies within a unit.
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
        data = compute(panel, by=by, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        m = data.observed.shape[0]
        colours = group_colors(m, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        names = group_names(data.labels, data.pooled, scene.lang)
        for g in range(m):
            fig.add_scatter(
                x=x,
                y=data.observed[g],
                mode="lines",
                name=names[g],
                line={"color": colours[g], "width": 2.2},
                hovertemplate=HOVER,
                showlegend=False,
            )
            scene.hline(float(data.n_units[g]), colours[g], dash="dot")
        scene.end_labels(x, list(data.observed.astype(float)), names, colours)
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(rangemode="tozero", title_text=label("viz.label.cbg_y", scene.lang))
        scene.note(label("viz.label.cbg_note", scene.lang))
        scene.default_title = label("viz.label.cbg_title", scene.lang, by=data.by)
        return fig


__all__ = ["coverage_by_group"]
