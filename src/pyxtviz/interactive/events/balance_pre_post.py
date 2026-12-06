"""``balance_pre_post``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.balance_pre_post`: the computation is the same
(``pyxtviz.data.balance_pre_post``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.balance_pre_post import DEFAULT_THRESHOLD, DEFAULT_WINDOW
from pyxtviz.data.events.balance_pre_post import balance_pre_post as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.events.balance_pre_post import _MAX_ROWS
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("balance_pre_post")
def balance_pre_post(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: int = DEFAULT_WINDOW,
    threshold: float = DEFAULT_THRESHOLD,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the standardised difference of covariates between treated units and controls.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Numeric columns or Stata-style terms (``"D.x"``); when omitted, the first numeric
        variables that change over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    window
        Periods before the event, and from it, over which each unit is averaged (default 3).
    threshold
        Half-width of the grey band: the absolute difference under which a covariate is usually
        read as balanced (default 0.1, a convention, not a test).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the difference
        before the event, the second the difference after it.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the two dots are named above the first row.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``window`` or ``threshold`` is invalid, the event is not defined, or no cohort has
        both treated units and controls.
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
        data = compute(
            panel,
            variables,
            indicator=indicator,
            event_period=event_period,
            window=window,
            threshold=threshold,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = len(data.names)
        shown = min(k, _MAX_ROWS)
        scene.height_for_rows(
            round(max(theme.panel_height * 0.8, 1.6 + 0.35 * shown) * PIXELS_PER_INCH), extra=0
        )
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        rows = np.arange(shown)
        pre, post = data.smd[0, :shown], data.smd[1, :shown]
        reach = float(np.nanmax(np.abs(np.concatenate([pre, post, [data.threshold]])))) * 1.15
        fig.add_shape(
            type="rect",
            xref="x",
            yref="y domain",
            x0=-data.threshold,
            x1=data.threshold,
            y0=0,
            y1=1,
            fillcolor=theme.grid,
            opacity=0.8,
            line={"width": 0},
            layer="below",
        )
        scene.vline(0.0, theme.muted, width=0.8)
        names = list(data.names[:shown])
        both = np.isfinite(pre) & np.isfinite(post)
        xs: list[float | None] = []
        ys: list[float | None] = []
        for i in np.flatnonzero(both):
            xs += [float(pre[i]), float(post[i]), None]
            ys += [float(i), float(i), None]
        fig.add_scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": theme.grey, "width": 1.5},
            hoverinfo="skip",
            showlegend=False,
        )
        for values, colour, hollow, when in (
            (pre, first, False, "before"),
            (post, second, True, "after"),
        ):
            fig.add_scatter(
                x=values,
                y=rows,
                mode="markers",
                marker={
                    "color": theme.background if hollow else colour,
                    "size": 10,
                    "line": {"color": colour, "width": 2},
                },
                text=names,
                hovertemplate=f"<b>%{{text}}</b><br>{when}: %{{x:.3f}}<extra></extra>",
                showlegend=False,
            )
        fig.update_yaxes(
            range=[shown - 0.5, -1.3],
            tickmode="array",
            tickvals=list(rows),
            ticktext=names,
            showgrid=False,
        )
        fig.update_xaxes(
            range=[-reach, reach], title_text=label("viz.label.bpp_xlabel", scene.lang)
        )
        top = int(np.flatnonzero(both)[0]) if both.any() else None
        if top is not None:
            left_first = pre[top] <= post[top]
            for value, key, colour, left in (
                (pre[top], "viz.label.bpp_before", first, left_first),
                (post[top], "viz.label.bpp_after", second, not left_first),
            ):
                fig.add_annotation(
                    x=float(value),
                    y=float(top),
                    text=label(key, scene.lang),
                    showarrow=False,
                    xanchor="right" if left else "left",
                    yanchor="bottom",
                    xshift=-4 if left else 4,
                    yshift=8,
                    font={"color": colour, "size": 12},
                )
        fig.add_annotation(
            text=label(
                "viz.label.bpp_note",
                scene.lang,
                threshold=data.threshold,
                n=data.n_balanced_before,
                k=k,
                cohorts=data.n_cohorts,
            ),
            xref="paper",
            yref="paper",
            x=0,
            y=-0.2,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.default_title = label("viz.label.bpp_title", scene.lang, k=k)
        return fig


__all__ = ["balance_pre_post"]
