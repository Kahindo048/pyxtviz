"""``ecdf_by_group``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.ecdf_by_group`: the computation is the same
(``pyxtviz.data.ecdf_by_group``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.ecdf_by_group import ecdf_by_group as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.interactive._canvas import (
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import group_names, label, p_text

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("ecdf_by_group")
def ecdf_by_group(
    panel: ExtendedPanelLike,
    variable: str | None = None,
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
        ``False`` removes the key of the groups.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``by`` is not given.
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
        data = compute(panel, variable, by=by, time=time, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        m = len(data.labels)
        colours = group_colors(m, scene.colors, pooled=theme.grey, missing=theme.muted).colors
        names = group_names(data.labels, data.pooled, scene.lang)
        for g in range(m):
            fig.add_scatter(
                x=data.x[g],
                y=data.cdf[g],
                mode="lines",
                name=names[g],
                line={"color": colours[g], "width": 2.2, "shape": "hv"},
                hovertemplate=f"<b>%{{fullData.name}}</b><br>{data.variable} ≤ %{{x:.4g}}"
                "<br>%{y:.1%}<extra></extra>",
                showlegend=True,
            )
        fig.update_layout(
            showlegend=True,
            legend={"x": 0.99, "xanchor": "right", "y": 0.05, "yanchor": "bottom"},
        )
        fig.update_xaxes(title_text=data.variable)
        fig.update_yaxes(
            range=[0, 1.02], tickformat=".0%", title_text=label("viz.label.ecdf_y", scene.lang)
        )
        if data.ks_statistic is not None and data.ks_pvalue is not None:
            scene.note(
                label(
                    "viz.label.ecdf_ks",
                    scene.lang,
                    d=data.ks_statistic,
                    p=p_text(data.ks_pvalue),
                )
            )
        scene.default_title = label(
            "viz.label.ecdf_title", scene.lang, name=data.variable, by=data.by
        )
        return fig


__all__ = ["ecdf_by_group"]
