"""``lag_scatter``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.lag_scatter`: the computation is the same
(``pyxtviz.data.lag_scatter``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.lag_scatter import lag_scatter as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("lag_scatter")
def lag_scatter(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lag: int = 1,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw a variable against its own lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term; when omitted, the first numeric variable that changes over
        time.
    lag
        The lag in calendar periods, from 1 to 50 (default 1).  A gap in the calendar removes the
        pair instead of pairing distant observations.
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
        Accepted for uniformity; each panel writes its own slope and correlation.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``lag`` is not a whole number from 1 to 50, or no unit is observed in two periods
        ``lag`` apart.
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
        data = compute(panel, variable, lag=lag, lang=scene.lang)
        theme = scene.theme
        fig = scene.subplots(
            1,
            2,
            subplot_titles=[
                label("viz.label.ls_overall", scene.lang),
                label("viz.label.ls_within", scene.lang),
            ],
            horizontal_spacing=0.08,
        )
        scene.height_for_rows(round(0.62 * theme.width * PIXELS_PER_INCH), extra=0)
        hover = (
            f"L{data.lag}.{data.variable} %{{x:.4g}}<br>{data.variable} %{{y:.4g}}<extra></extra>"
        )
        for col, kind, part, rho, colour in (
            (1, "overall", data.overall, data.rho_overall, scene.colors[0]),
            (2, "within", data.within, data.rho_within, scene.colors[1 % len(scene.colors)]),
        ):
            scene.cloud(part.x, part.y, colour, hover, row=1, col=col)
            if kind == "overall":  # no change at all: the 45-degree line
                low = float(min(np.min(part.x), np.min(part.y)))
                high = float(max(np.max(part.x), np.max(part.y)))
                fig.add_scatter(
                    x=[low, high],
                    y=[low, high],
                    mode="lines",
                    line={"color": theme.grey, "width": 1},
                    hoverinfo="skip",
                    showlegend=False,
                    row=1,
                    col=col,
                )
            if np.isfinite(part.slope):
                reach = np.array([np.min(part.x), np.max(part.x)])
                fig.add_scatter(
                    x=reach,
                    y=part.intercept + part.slope * reach,
                    mode="lines",
                    line={"color": theme.ink, "width": 1.5, "dash": "dash"},
                    hoverinfo="skip",
                    showlegend=False,
                    row=1,
                    col=col,
                )
            fig.add_annotation(
                text=label(
                    "viz.label.ls_fit", scene.lang, slope=part.slope, rho=rho, n=data.n_pairs
                ),
                xref="x domain" if col == 1 else "x2 domain",
                yref="y domain" if col == 1 else "y2 domain",
                x=0.03,
                y=0.97,
                xanchor="left",
                yanchor="top",
                showarrow=False,
                font={"color": theme.muted, "size": 11},
            )
            fig.update_xaxes(title_text=f"L{data.lag}.{data.variable}", row=1, col=col)
        fig.update_yaxes(title_text=data.variable, row=1, col=1)
        scene.default_title = label(
            "viz.label.ls_title", scene.lang, name=data.variable, lag=data.lag
        )
        return fig


__all__ = ["lag_scatter"]
