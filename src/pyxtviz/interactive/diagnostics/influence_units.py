"""``influence_units``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.influence_units`: the computation is the same
(``pyxtviz.data.influence_units``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.influence_units import influence_units as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.influence_units import DEFAULT_TOP
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("influence_units")
def influence_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    x: str | None = None,
    y: str | None = None,
    statistic: str = "mean",
    top: int = DEFAULT_TOP,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a statistic of the panel without each of the units that move it the most.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The variable of ``"mean"`` and ``"sd"``; when omitted, the first numeric variable that
        changes over time.
    x, y
        The two variables of ``"corr"``, ``"slope"`` (of ``y`` on ``x``) and ``"within_slope"``.
    statistic
        ``"mean"`` (default), ``"sd"``, ``"corr"``, ``"slope"`` or ``"within_slope"``.
    top
        Units drawn: those whose removal moves the statistic the most (default 15).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the
        units and the units that change the sign.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; there is no key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``statistic`` or ``top`` is invalid, the variables do not fit the statistic, or it
        cannot be computed without each unit.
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
        data = compute(panel, variable, x=x, y=y, statistic=statistic, lang=scene.lang)
        if isinstance(top, bool) or not isinstance(top, (int, np.integer)) or top < 1:
            key = "viz.option.inf_top"
            raise VizError(message(key, scene.lang, top=top), key=key)
        data = compute(panel, variable, x=x, y=y, statistic=statistic, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        shift = np.abs(data.shift)
        shift[np.isnan(shift)] = -1.0
        chosen = np.argsort(-shift, kind="stable")[: int(top)]
        chosen = chosen[np.argsort(data.without[chosen], kind="stable")]
        scene.height_for_rows(
            round(max(theme.panel_height, 0.28 * chosen.size + 1.6) * PIXELS_PER_INCH), extra=0
        )
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        rows = np.arange(chosen.size)
        values = data.without[chosen]
        flips = np.sign(values) * np.sign(data.full) < 0
        scene.vline(float(data.full), theme.ink, width=1.8)
        xs: list[float | None] = []
        ys: list[float | None] = []
        for row, value in zip(rows, values, strict=True):
            xs += [float(data.full), float(value), None]
            ys += [float(row), float(row), None]
        fig.add_scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": theme.grid, "width": 1.5},
            hoverinfo="skip",
            showlegend=False,
        )
        labels = [str(unit) for unit in data.labels[chosen]]
        fig.add_scatter(
            x=values,
            y=rows,
            mode="markers",
            marker={
                "color": [second if flip else first for flip in flips],
                "size": 10,
                "line": {"color": theme.background, "width": 1},
            },
            text=labels,
            customdata=values - data.full,
            hovertemplate=(
                "<b>%{text}</b><br>without it %{x:.4g}<br>change %{customdata:+.4g}<extra></extra>"
            ),
            showlegend=False,
        )
        fig.update_yaxes(
            range=[-0.7, chosen.size - 0.3],
            tickmode="array",
            tickvals=list(rows),
            ticktext=labels,
            showgrid=False,
        )
        fig.update_xaxes(title_text=label("viz.label.inf_x", scene.lang))
        fig.add_annotation(
            text=label("viz.label.inf_all", scene.lang, full=data.full),
            x=float(data.full),
            y=1.0,
            xref="x",
            yref="y domain",
            xanchor="left",
            yanchor="top",
            xshift=4,
            yshift=-3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        name = label(
            f"viz.label.inf_{data.statistic}",
            scene.lang,
            name=data.names[0],
            x=data.names[0],
            y=data.names[-1],
        )
        valid = data.without[np.isfinite(data.without)]
        top_unit = data.most_influential
        fields = {
            "unit": data.labels[top_unit],
            "without": data.without[top_unit],
            "n": data.n_reversing,
            "total": data.n_units,
        }
        note = label(
            "viz.label.inf_note" if data.n_reversing else "viz.label.inf_note_stable",
            scene.lang,
            **fields,
        )
        headline = label(
            "viz.label.inf_title",
            scene.lang,
            statistic=name,
            low=float(np.min(valid)),
            high=float(np.max(valid)),
            full=data.full,
        )
        scene.default_title = f"{headline}\n{note}"
        return fig


__all__ = ["influence_units"]
