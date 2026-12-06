"""``treemap_share``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.treemap_share`: the computation is the same
(``pyxtviz.data.treemap_share``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.treemap_share import treemap_share as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.heterogeneity.treemap_share import _NAMED_FROM
from pyxtviz.style.labels import group_names, label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("treemap_share")
def treemap_share(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    period: Any = None,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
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
    width, height
        Size in pixels (default: the size of the theme).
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
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the variable has negative values or a zero total in the period, or ``by`` varies within
        a unit.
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
        data = compute(panel, variable, by=by, period=period, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        n_groups = len(data.group_labels)
        colours = group_colors(
            n_groups, scene.colors, pooled=theme.grey, missing=theme.muted
        ).colors
        if data.by is None:
            colours = (scene.colors[0],)
        for (x, y, w, h), name, g, share in zip(
            data.rectangles, data.names, data.group, data.share, strict=True
        ):
            text = label("viz.label.tm_others", scene.lang) if name is None else str(name)
            fill = with_opacity(colours[int(g)], 0.9 if name is not None else 0.55)
            pattern = scene.pattern(int(g), fill)
            fig.add_scatter(
                x=[x, x + w, x + w, x, x],
                y=[y, y, y + h, y + h, y],
                mode="lines",
                fill="toself",
                fillcolor=fill,
                **({"fillpattern": pattern} if pattern else {}),
                line={"color": theme.background, "width": 1.5},
                hoveron="fills",
                hoverinfo="text",
                hovertext=f"<b>{text}</b><br>{100 * share:.1f} %",
                showlegend=False,
            )
            if share >= _NAMED_FROM and w * h > 0:
                fig.add_annotation(
                    x=x + w / 2,
                    y=y + h / 2,
                    text=f"<b>{text}<br>{100 * share:.0f} %</b>"
                    if share >= 0.03
                    else f"<b>{text}</b>",
                    showarrow=False,
                    font={"color": theme.background, "size": 12 if share >= 0.03 else 10},
                )
        fig.update_xaxes(range=[0, 1], visible=False)
        fig.update_yaxes(range=[1, 0], visible=False)
        if data.by is not None:
            names = group_names(data.group_labels, data.group_pooled, scene.lang)
            for colour, name, share in zip(colours, names, data.group_share, strict=True):
                fig.add_scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    marker={"color": colour, "size": 12, "symbol": "square"},
                    name=f"{name} ({100 * share:.0f} %)",
                    hoverinfo="skip",
                )
            fig.update_layout(showlegend=True)
        scene.note(
            label(
                "viz.label.tm_note",
                scene.lang,
                total=data.total,
                period=calendar.labels([data.position])[0],
                n=data.n_units,
            ),
            y=-0.02,
        )
        scene.default_title = (
            label("viz.label.tm_title_by", scene.lang, name=data.variable, by=data.by)
            if data.by
            else label("viz.label.tm_title", scene.lang, name=data.variable)
        )
        return fig


__all__ = ["treemap_share"]
