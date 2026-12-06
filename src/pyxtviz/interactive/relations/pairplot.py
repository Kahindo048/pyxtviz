"""``pairplot``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.pairplot`: the computation is the same
(``pyxtviz.data.pairplot``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import sqrt
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.pairplot import MAX_POINTS
from pyxtviz.data.relations.pairplot import pairplot as compute
from pyxtviz.draw.points import point_style
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.relations.pairplot import _limits
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("pairplot")
def pairplot(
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
    """Draw a matrix of scatter plots with the overall, between and within correlations.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most five, with a warning if there are more).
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
        Accepted for uniformity; the note under the matrix says what the dots are.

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
        theme = scene.theme
        k = len(data.names)
        fig = scene.subplots(k, k, horizontal_spacing=0.025, vertical_spacing=0.025)
        scene.height_for_rows(round(1.5 * PIXELS_PER_INCH), extra=round(0.9 * PIXELS_PER_INCH))
        grey, accent = theme.grey, scene.colors[1 % len(scene.colors)]
        lims = [_limits(data.sample[:, j]) for j in range(k)]
        style = point_style(data.n_drawn)
        small = round(sqrt(min(style.size, 6.0)) * PIXELS_PER_INCH / 72, 1)
        for i in range(k):
            for j in range(k):
                where = {"row": i + 1, "col": j + 1}
                cell = i * k + j + 1
                if i == j:  # the histogram of the variable
                    fig.add_bar(
                        x=data.hist_edges[j][:-1],
                        y=data.hist_counts[j],
                        width=np.diff(data.hist_edges[j]),
                        offset=0,
                        marker={"color": scene.colors[0], "line": {"width": 0}},
                        opacity=0.8,
                        hovertemplate=(
                            f"{data.names[j]} from %{{x:.4g}}<br>%{{y}} observations<extra></extra>"
                        ),
                        showlegend=False,
                        **where,
                    )
                    fig.update_xaxes(range=list(lims[j]), **where)
                    fig.update_yaxes(showticklabels=False, ticks="", showgrid=False, **where)
                elif i > j:  # observations and unit means of the pair
                    hover = (
                        f"{data.names[j]} %{{x:.4g}}<br>{data.names[i]} %{{y:.4g}}<extra></extra>"
                    )
                    fig.add_scatter(
                        x=data.sample[:, j],
                        y=data.sample[:, i],
                        mode="markers",
                        marker={
                            "color": grey,
                            "size": small,
                            "opacity": min(style.alpha, 0.5),
                            "line": {"width": 0},
                        },
                        hovertemplate=hover,
                        showlegend=False,
                        **where,
                    )
                    mean_x, mean_y = data.between[(i, j)]
                    fig.add_scatter(
                        x=mean_x,
                        y=mean_y,
                        mode="markers",
                        marker={
                            "color": accent,
                            "size": round(sqrt(16.0) * PIXELS_PER_INCH / 72, 1),
                            "line": {"color": theme.background, "width": 0.5},
                        },
                        hovertemplate=(
                            f"unit mean<br>{data.names[j]} %{{x:.4g}}<br>{data.names[i]} %{{y:.4g}}"
                            "<extra></extra>"
                        ),
                        showlegend=False,
                        **where,
                    )
                    fig.update_xaxes(range=list(lims[j]), **where)
                    fig.update_yaxes(range=list(lims[i]), **where)
                else:  # the three correlations of the pair
                    fig.update_xaxes(visible=False, **where)
                    fig.update_yaxes(visible=False, **where)
                    for line, (name, colour) in enumerate(
                        (("overall", theme.ink), ("between", accent), ("within", theme.muted))
                    ):
                        r = data.corr[name][i, j]
                        fig.add_annotation(
                            text=label(
                                f"viz.label.pp_{name}",
                                scene.lang,
                                r="-" if np.isnan(r) else f"{r:.2f}",
                            ),
                            xref=f"x{cell} domain" if cell > 1 else "x domain",
                            yref=f"y{cell} domain" if cell > 1 else "y domain",
                            x=0.5,
                            y=0.78 - 0.28 * line,
                            showarrow=False,
                            font={"color": colour, "size": 11},
                        )
                if i < k - 1:
                    fig.update_xaxes(showticklabels=False, **where)
                if j > 0 and i != j:
                    fig.update_yaxes(showticklabels=False, **where)
        for j in range(k):
            fig.update_xaxes(title_text=data.names[j], title_font={"size": 11}, row=k, col=j + 1)
        for i in range(k):
            fig.update_yaxes(title_text=data.names[i], title_font={"size": 11}, row=i + 1, col=1)
        note = label("viz.label.pp_note", scene.lang)
        if data.sampled:
            note += label("viz.label.pp_sampled", scene.lang, drawn=MAX_POINTS, n=data.n_obs)
        scene.note(note, y=-0.08)
        scene.default_title = label("viz.label.pp_title", scene.lang, k=k)
        return fig


__all__ = ["pairplot"]
