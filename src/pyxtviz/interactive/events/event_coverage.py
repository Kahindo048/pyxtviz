"""``event_coverage``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.event_coverage`: the computation is the same
(``pyxtviz.data.event_coverage``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.event_coverage import event_coverage as compute
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("event_coverage")
def event_coverage(
    panel: ExtendedPanelLike,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    required: float = 1.0,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the share of treated units observed at each period from the event.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    required
        Share of the treated units that must be observed for a step to be in the shaded common
        window, above 0 and at most 1 (default 1: every treated unit).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the coverage.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the window is named on the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``required`` is invalid or the event is not defined (give exactly one of ``indicator``
        and ``event_period``).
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
            indicator=indicator,
            event_period=event_period,
            required=required,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        colour = scene.colors[0]
        x = data.steps.astype(float)
        if data.window is not None:
            fig.add_shape(
                type="rect",
                xref="x",
                yref="y domain",
                x0=data.window[0] - 0.5,
                x1=data.window[1] + 0.5,
                y0=0,
                y1=1,
                fillcolor=theme.grid,
                opacity=0.8,
                line={"width": 0},
                layer="below",
            )
        fig.add_scatter(
            x=x,
            y=data.share,
            mode="lines",
            line={"color": colour, "width": 2.4, "shape": "hvh"},
            fill="tozeroy",
            fillcolor=with_opacity(colour, 0.35),
            customdata=data.count,
            hovertemplate=(
                "step %{x:.0f}<br>%{y:.1%} of the treated units<br>%{customdata} units"
                "<extra></extra>"
            ),
            showlegend=False,
        )
        scene.vline(0.0, theme.muted, dash="dot")
        fig.update_yaxes(
            range=[0, 1.18],
            tickvals=[0, 0.25, 0.5, 0.75, 1.0],
            tickformat=".0%",
            title_text=label("viz.label.ec_ylabel", scene.lang),
        )
        fig.update_xaxes(title_text=label("viz.label.ec_xlabel", scene.lang, event=data.event))
        if data.window is None:
            text = label(
                "viz.label.ec_window_none", scene.lang, share=data.required, n=data.n_treated
            )
        else:
            key = "viz.label.ec_window_all" if data.required >= 1 else "viz.label.ec_window_share"
            text = label(
                key,
                scene.lang,
                share=data.required,
                n=data.n_treated,
                start=f"{data.window[0]:+d}".replace("+0", "0"),
                end=f"{data.window[1]:+d}".replace("+0", "0"),
            )
        scene.corner_note(text)
        fig.add_annotation(
            text=label("viz.label.ec_event", scene.lang),
            x=0.0,
            y=0.0,
            xref="x",
            yref="y domain",
            xanchor="left",
            yanchor="bottom",
            xshift=3,
            yshift=3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.default_title = label("viz.label.ec_title", scene.lang)
        return fig


__all__ = ["event_coverage"]
