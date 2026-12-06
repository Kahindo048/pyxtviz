"""``transition``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.transition`: the computation is the same
(``pyxtviz.data.transition``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

from pyxtpanel.extend import Lang

from pyxtviz.data.dynamics.transition import transition as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("transition")
def transition(
    panel: Any,
    variable: str,
    *,
    gaps: Literal["bridge", "strict"] = "bridge",
    bins: int | Sequence[float] | None = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the row percentages of ``xttrans`` as a heat map with the value in each cell.

    The options are those of ``PanelData.xttrans``; the number of transitions that bridge a
    calendar gap is written on the figure when there are some.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A discrete variable, or a continuous one cut with ``bins``.
    gaps
        ``"bridge"`` (default, Stata): pair each observation with the unit's next row, whatever the
        calendar gap.  ``"strict"``: only pairs of consecutive periods.
    bins
        Discretize a continuous variable first (an addition of the package, not in Stata): an
        integer ``k`` cuts it at its ``k``-quantiles, a list gives the cut points.  Values are
        replaced by the number of the class, ``0`` for the lowest.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title (the number of transitions), a text, or ``""``.
    legend
        Accepted for uniformity; the heat map has a colour bar instead.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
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
        data = compute(panel, variable, gaps=gaps, bins=bins, lang=scene.lang)
        theme, fig = scene.theme, scene.fig
        matrix = data.percent
        scene.height_for_rows(
            round(max(0.94 * theme.panel_height, 0.45 * matrix.shape[0] + 1.4) * PIXELS_PER_INCH),
            extra=0,
        )
        fig.add_heatmap(
            z=matrix,
            x=[f"{v:g}" for v in data.to_values],
            y=[f"{v:g}" for v in data.from_values],
            zmin=0,
            zmax=100,
            colorscale=[[0, theme.background], [1, scene.colors[0]]],
            text=[[f"{value:.1f}" for value in row] for row in matrix],
            texttemplate="%{text}",
            hovertemplate="%{y} → %{x}<br>%{z:.1f} %<extra></extra>",
            colorbar={
                "title": {"text": "%", "font": {"color": theme.muted}},
                "outlinewidth": 0,
                "thickness": 14,
            },
        )
        fig.update_xaxes(
            type="category", showgrid=False, title_text=label("viz.label.trans_to", scene.lang)
        )
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            title_text=label("viz.label.trans_from", scene.lang),
        )
        note = label("viz.label.trans_note", scene.lang, n=data.n_trans)
        if data.n_bridged:
            key = "viz.label.trans_dropped" if data.gaps == "strict" else "viz.label.trans_bridged"
            note += "; " + label(key, scene.lang, n=data.n_bridged)
        scene.note(note, y=1.08)
        return fig


__all__ = ["transition"]
