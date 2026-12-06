"""``corr_heatmap``, interactive: the overall, between and within correlations (plotly).

The plotly version of :func:`pyxtviz.corr_heatmap`: the same computation
(``pyxtviz.data.corr_heatmap``), the same arguments (``width`` and ``height`` in pixels instead of
``figsize``; there is no ``ax``).  What the screen adds: the two variables, the correlation and the
number of points behind it when the pointer is over a cell.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.corr_heatmap import corr_heatmap as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.relations.corr_heatmap import _NUMBERS_UP_TO
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("corr_heatmap")
def corr_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the overall, between and within correlations of some variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        A diverging palette (default ``blue_vermilion``); other kinds are ignored here.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If fewer than two variables are given or can be chosen.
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
        data = compute(panel, variables, lang=scene.lang)
        k = len(data.names)
        kinds = ("overall", "between", "within")
        fig = scene.subplots(
            1,
            3,
            shared_yaxes=True,
            subplot_titles=[label(f"viz.label.ch_{kind}", scene.lang) for kind in kinds],
            horizontal_spacing=0.03,
        )
        scene.height_for_rows(round((0.5 * scene.theme.width + 0.1 * k) * PIXELS_PER_INCH), extra=0)
        scene.plot_background = scene.theme.grid  # a correlation that is not defined
        names = list(data.names)
        for column, kind in enumerate(kinds, start=1):
            matrix = data.corr[kind]
            fig.add_heatmap(
                z=matrix,
                x=names,
                y=names,
                customdata=data.n[kind],
                zmin=-1.0,
                zmax=1.0,
                colorscale=scene.diverging_colorscale,
                showscale=column == 3,
                colorbar={
                    "title": {
                        "text": label("viz.label.ch_bar", scene.lang),
                        "font": {"color": scene.theme.muted},
                    },
                    "tickvals": [-1, 0, 1],
                    "outlinewidth": 0,
                    "thickness": 14,
                    "len": 0.8,
                },
                hoverongaps=False,
                hovertemplate="%{y} × %{x}<br>r = %{z:.3f}<br>n = %{customdata:.0f}<extra></extra>",
                xgap=0,
                ygap=0,
                **(
                    {"text": _cells(matrix), "texttemplate": "%{text}", "textfont": {"size": 11}}
                    if k <= _NUMBERS_UP_TO
                    else {}
                ),
                row=1,
                col=column,
            )
        fig.update_xaxes(type="category", showgrid=False, tickangle=-90)
        fig.update_yaxes(type="category", autorange="reversed", showgrid=False)
        fig.update_annotations(font={"size": 12, "color": scene.theme.muted})
        scene.default_title = label("viz.label.ch_title", scene.lang, k=k)
        return scene.fig


def _cells(matrix: Any) -> list[list[str]]:
    """Return the text of each cell: the correlation with two decimals, ``.`` when undefined."""
    return [["." if np.isnan(value) else f"{value:.2f}" for value in row] for row in matrix]


__all__ = ["corr_heatmap"]
