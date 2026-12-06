"""``top_bottom``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.top_bottom`: the computation is the same
(``pyxtviz.data.top_bottom``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.top_bottom import top_bottom as compute
from pyxtviz.draw.groups import MAX_COLOURED
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("top_bottom")
def top_bottom(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = 5,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the units with the highest and the lowest values in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units at the head and at the tail, from 1 to 20 (default 5).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per persistent unit.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note explains the colours.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``n`` is not from 1 to 20, or no period has ``2 * n`` units.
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
        data = compute(panel, variable, n=n, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        m = data.positions.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.4 + 0.3 * (2 * data.n + 1)) * PIXELS_PER_INCH), extra=0
        )
        persistent = np.argsort(-data.appearances, kind="stable")[
            : min(MAX_COLOURED, len(scene.colors))
        ]
        colour_of = {
            int(u): scene.colors[i] for i, u in enumerate(persistent) if data.appearances[u] >= 2
        }
        names = [str(p) for p in calendar.labels(data.positions)]
        xs: list[int] = []
        ys: list[int] = []
        texts: list[str] = []
        colours: list[str] = []
        details: list[list[object]] = []
        # row r of the table: 0..n-1 the head (rank 1 first), n is a gap, then the tail
        for part, codes, values, offset in (
            ("top", data.top_code, data.top_value, 0),
            ("bottom", data.bottom_code[::-1], data.bottom_value[::-1], data.n + 1),
        ):
            for j in range(m):
                for r in range(data.n):
                    unit = int(codes[r, j])
                    text = f"{data.unit_labels[unit]}  {values[r, j]:.3g}"
                    xs.append(j)
                    ys.append(offset + r)
                    texts.append(f"<b>{text}</b>" if unit in colour_of else text)
                    colours.append(colour_of.get(unit, theme.muted))
                    details.append(
                        [str(data.unit_labels[unit]), float(values[r, j]), names[j], part]
                    )
        fig.add_scatter(
            x=xs,
            y=ys,
            mode="markers+text",
            marker={"size": 36, "opacity": 0},
            text=texts,
            textposition="middle center",
            textfont={"color": colours, "size": 12},
            customdata=details,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>%{customdata[2]}<br>value %{customdata[1]:.4g}"
                "<br>%{customdata[3]}<extra></extra>"
            ),
            showlegend=False,
        )
        fig.add_shape(
            type="line",
            xref="x domain",
            yref="y",
            x0=0,
            x1=1,
            y0=data.n,
            y1=data.n,
            line={"color": theme.grid, "width": 1},
        )
        fig.update_xaxes(
            range=[-0.6, m - 0.4],
            tickmode="array",
            tickvals=list(range(m)),
            ticktext=names,
            side="top",
            showgrid=False,
            showline=False,
            ticks="",
        )
        fig.update_yaxes(
            range=[2 * data.n + 0.5, -0.8],
            tickmode="array",
            tickvals=[(data.n - 1) / 2, data.n + 1 + (data.n - 1) / 2],
            ticktext=[
                label("viz.label.tb_top", scene.lang),
                label("viz.label.tb_bottom", scene.lang),
            ],
            tickangle=-90,
            showgrid=False,
            showline=False,
            ticks="",
        )
        scene.note(label("viz.label.tb_note", scene.lang, m=m), y=-0.04)
        scene.default_title = label("viz.label.tb_title", scene.lang, name=data.variable)
        return fig


__all__ = ["top_bottom"]
