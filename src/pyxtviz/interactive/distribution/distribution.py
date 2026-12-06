"""``distribution``, interactive: how a variable spreads between units and within units (plotly).

The plotly version of :func:`pyxtviz.distribution`: the same computation
(``pyxtviz.data.distribution``), the same arguments (``width`` and ``height`` in pixels instead of
``figsize``; there is no ``ax``).  What the screen adds: the bounds and the count of a bar, or the
quartiles of a box, when the pointer is over it, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.distribution import check_style
from pyxtviz.data.distributions.distribution import distribution as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("distribution")
def distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    style: Literal["hist", "box"] = "hist",
    bins: int = 30,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Histograms (or boxes) of the unit means and of the within values of a variable.

    The within values are shifted by the overall mean, as in ``xtsum``, so that both panels share
    the scale of the variable.  Each panel says its standard deviation.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Name of a numeric variable or a Stata-style term; when omitted, the first numeric variable
        that changes over time.
    style
        ``"hist"`` (histograms, default) or ``"box"`` (box plots).
    bins
        Number of bins of each histogram (``style="hist"``).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the panels carry their own titles.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``style`` is not ``"hist"`` or ``"box"``, or ``bins`` is not a positive integer.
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
        chosen = check_style(style, bins, scene.lang)
        data = compute(panel, variable, lang=scene.lang)
        scene.subplots(
            1,
            2,
            shared_xaxes="all" if chosen == "hist" else False,
            subplot_titles=[
                label("viz.label.dist_between", scene.lang),
                label("viz.label.dist_within", scene.lang),
            ],
            horizontal_spacing=0.08,
        )
        parts = (
            (data.between, scene.colors[0], "viz.label.dist_units", data.sd_between),
            (
                data.within,
                scene.colors[1 % len(scene.colors)],
                "viz.label.dist_observations",
                data.sd_within,
            ),
        )
        for column, (sample, colour, ylabel, sd) in enumerate(parts, start=1):
            if chosen == "hist":
                _histogram(scene.fig, sample, bins, colour, scene.theme.background, column)
                scene.fig.update_yaxes(
                    title_text=label(ylabel, scene.lang), row=1, col=column, showgrid=True
                )
            else:
                scene.fig.add_box(
                    x=sample,
                    orientation="h",
                    name=label(ylabel, scene.lang),
                    marker={"color": colour, "size": 3},
                    line={"color": scene.theme.ink, "width": 1.2},
                    fillcolor=colour,
                    opacity=0.7,
                    boxpoints="outliers",
                    showlegend=False,
                    row=1,
                    col=column,
                )
                scene.fig.update_yaxes(showticklabels=False, row=1, col=column)
            scene.fig.update_xaxes(title_text=data.variable, row=1, col=column)
            scene.corner_note(label("viz.label.dist_sd", scene.lang, sd=sd), row=1, col=column)
        scene.fig.update_annotations(font={"size": 12, "color": scene.theme.muted})
        return scene.fig


def _histogram(fig: go.Figure, sample: Any, bins: int, colour: str, edge: str, column: int) -> None:
    """Add the histogram of ``sample`` as bars: the bounds and the count of each bin on hover."""
    counts, edges = np.histogram(np.asarray(sample, dtype=float), bins=bins)
    fig.add_bar(
        x=(edges[:-1] + edges[1:]) / 2,
        y=counts,
        width=np.diff(edges),
        customdata=np.column_stack([edges[:-1], edges[1:]]),
        marker={"color": colour, "opacity": 0.85, "line": {"color": edge, "width": 0.5}},
        hovertemplate="[%{customdata[0]:.4g}, %{customdata[1]:.4g})<br>%{y}<extra></extra>",
        showlegend=False,
        row=1,
        col=column,
    )


__all__ = ["distribution"]
