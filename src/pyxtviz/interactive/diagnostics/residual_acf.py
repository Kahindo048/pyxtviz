"""``residual_acf``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.residual_acf`: the computation is the same
(``pyxtviz.data.residual_acf``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.residual_acf import residual_acf as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, p_text

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("residual_acf")
def residual_acf(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the autocorrelation of the residuals and of their first differences.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    max_lag
        Largest lag, from 1 to 20 (default 8).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the graphs are named above them.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``max_lag`` is invalid, no unit has two consecutive observations, or the first
        differences are all zero.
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
        data = compute(panel, variable, max_lag=max_lag, lang=scene.lang)
        theme = scene.theme
        fig = scene.subplots(
            1,
            2,
            shared_yaxes=True,
            horizontal_spacing=0.05,
            subplot_titles=[
                label("viz.label.racf_left", scene.lang),
                label("viz.label.racf_right", scene.lang),
            ],
        )
        scene.height_for_rows(round(0.5 * theme.width * PIXELS_PER_INCH), extra=0)
        colour = scene.colors[0]
        for col, part in ((1, data.levels), (2, data.differences)):
            lags = part.lags.astype(float)
            scene.band(lags, -part.band, part.band, theme.grey, opacity=0.35, row=1, col=col)
            scene.hline(0.0, theme.ink, dash="solid", width=0.8, row=1, col=col)
            fig.add_bar(
                x=lags,
                y=np.nan_to_num(part.overall),
                width=0.5,
                marker={"color": colour},
                customdata=part.overall,
                hovertemplate="lag %{x:.0f}<br>autocorrelation %{customdata:.3f}<extra></extra>",
                showlegend=False,
                row=1,
                col=col,
            )
            fig.update_xaxes(
                tickmode="array",
                tickvals=list(lags),
                title_text=label("viz.label.racf_x", scene.lang),
                row=1,
                col=col,
            )
        fig.update_yaxes(
            range=[-1.05, 1.05], title_text=label("viz.label.racf_y", scene.lang), row=1, col=1
        )
        # the first autocorrelation that independent errors leave in the differences
        fig.add_scatter(
            x=[0.55, 1.45],
            y=[-0.5, -0.5],
            mode="lines",
            line={"color": theme.ink, "width": 2, "dash": "dot"},
            hoverinfo="skip",
            showlegend=False,
            row=1,
            col=2,
        )
        fig.add_annotation(
            text=label("viz.label.racf_expected", scene.lang),
            x=1.5,
            y=-0.5,
            xref="x2",
            yref="y2",
            xanchor="left",
            yanchor="middle",
            xshift=3,
            showarrow=False,
            font={"color": theme.ink, "size": 11},
        )
        fig.add_annotation(
            text=label(
                "viz.label.racf_slope", scene.lang, slope=data.test.slope, se=data.test.stderr
            ),
            x=0.98,
            y=0.04,
            xref="x2 domain",
            yref="y2 domain",
            xanchor="right",
            yanchor="bottom",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.default_title = label(
            "viz.label.racf_title",
            scene.lang,
            name=data.variable,
            df=data.test.n_units - 1,
            stat=data.test.statistic,
            p=p_text(data.test.pvalue),
        )
        return fig


__all__ = ["residual_acf"]
