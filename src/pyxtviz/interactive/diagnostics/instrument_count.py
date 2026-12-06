"""``instrument_count``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.instrument_count`: the computation is the same
(``pyxtviz.data.instrument_count``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.instrument_count import instrument_count as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("instrument_count")
def instrument_count(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    transform: str = "fd",
    exog: Sequence[str] = (),
    max_lag: int | None = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the number of instruments of a dynamic-panel estimator against the number of units.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        The dependent variable (a column); when omitted, the first numeric variable that changes
        over time.
    lags
        Lags of the variable among the regressors, from 0 to 10 (default 1).
    transform
        ``"fd"`` (first differences, default) or ``"fod"`` (forward orthogonal deviations).
    exog
        Other regressors that must exist after the transformation; each adds one instrument.
    max_lag
        The largest limit on the lags counted (default: as far as the calendar allows).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the two
        counts.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lines are named at their end.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``transform``, ``lags`` or ``max_lag`` is invalid, or no equation is usable.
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
            variable,
            lags=lags,
            transform=transform,
            exog=exog,
            max_lag=max_lag,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        x = data.limits.astype(float)
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        n = float(data.n_units_usable)
        scene.hline(n, theme.ink, dash="dash", width=1.4)
        for values, colour, symbol, dash, key in (
            (data.uncollapsed, first, "circle", "solid", "viz.label.ic_uncollapsed"),
            (data.collapsed, second, "square", "dash", "viz.label.ic_collapsed"),
        ):
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines+markers",
                line={"color": colour, "width": 2, "dash": dash},
                marker={"symbol": symbol, "size": 7},
                name=label(key, scene.lang),
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>up to lag %{x:.0f}"
                    "<br>%{y} instruments<extra></extra>"
                ),
                showlegend=False,
            )
        fig.update_yaxes(
            range=[0, max(float(np.max(data.uncollapsed)), n) * 1.12],
            title_text=label("viz.label.ic_ylabel", scene.lang),
        )
        pad = 0.16 * ((x.max() - x.min()) or 1.0)
        fig.update_xaxes(
            range=[float(x.min()) - pad, float(x.max()) + pad],
            dtick=1,
            title_text=label("viz.label.ic_xlabel", scene.lang),
        )
        fig.add_annotation(
            text=label("viz.label.ic_units", scene.lang, n=data.n_units_usable),
            x=0.0,
            y=n,
            xref="x domain",
            yref="y",
            xanchor="left",
            yanchor="bottom",
            xshift=4,
            yshift=3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.end_labels(
            x,
            [data.uncollapsed.astype(float), data.collapsed.astype(float)],
            [
                label("viz.label.ic_uncollapsed", scene.lang),
                label("viz.label.ic_collapsed", scene.lang),
            ],
            [first, second],
        )
        above = data.first_limit_above_units
        headline = label(
            "viz.label.ic_title",
            scene.lang,
            name=data.variable,
            lags=data.lags,
            transform=data.transform,
            u=int(data.uncollapsed[-1]),
            n=data.n_units_usable,
        )
        note = label("viz.label.ic_note", scene.lang, m=above) if above is not None else ""
        scene.default_title = "\n".join([headline, note]) if note else headline
        return fig


__all__ = ["instrument_count"]
