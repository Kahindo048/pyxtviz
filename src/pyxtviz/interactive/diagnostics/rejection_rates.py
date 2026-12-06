"""``rejection_rates``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.rejection_rates`: the computation is the same
(``pyxtviz.data.rejection_rates``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.rejection_rates import DEFAULT_MAX_UNITS, DEFAULT_REPLICATIONS
from pyxtviz.data.diagnostics.rejection_rates import rejection_rates as compute
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("rejection_rates")
def rejection_rates(
    panel: ExtendedPanelLike,
    *,
    tests: Sequence[str] = ("pesaran_cd",),
    strengths: Sequence[float] | None = None,
    replications: int = DEFAULT_REPLICATIONS,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sim_seed: int = 0,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the size and the power of panel tests simulated on the shape of a panel.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``); only its units and periods are used, not
        its values.
    tests
        Names of the tests, all of one kind: unit roots (``fisher``, ``im_pesaran_shin``,
        ``levin_lin_chu``, ``breitung``, ``harris_tzavalis``, ``cips``) or cross-sectional
        dependence (``pesaran_cd``, ``lm_cross_section``, ``friedman``, ``frees``).  Default
        ``("pesaran_cd",)``.
    strengths
        Strengths of the alternative, increasing, the first being 0 (the null): ``1 - rho`` for
        unit roots, the loading of a common factor for dependence.  Default: five values.
    replications
        Panels simulated for each strength, at least 10 (default 100).
    level
        Level of the decision, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Simulate this many units, a reproducible sample, when the panel has more (default 40).
    sim_seed
        Seed of the simulation and of that sample.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per test.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the curves are named at their end.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If an option is invalid, ``panel`` is not a ``PanelData``, or no test can run on its shape.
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
            tests=tests,
            strengths=strengths,
            replications=replications,
            level=level,
            lags=lags,
            max_units=max_units,
            sim_seed=sim_seed,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        x = data.strengths
        percent = 100 * data.level
        fig.add_shape(
            type="rect",
            xref="x domain",
            yref="y",
            x0=0,
            x1=1,
            y0=data.level - data.band,
            y1=data.level + data.band,
            fillcolor=theme.grid,
            opacity=0.6,
            line={"width": 0},
            layer="below",
        )
        scene.hline(float(data.level), theme.ink, dash="dash", width=1.4)
        fig.add_annotation(
            text=label("viz.label.rr_level", scene.lang, level=percent),
            x=1.0,
            y=float(data.level),
            xref="x domain",
            yref="y",
            xanchor="right",
            yanchor="bottom",
            xshift=-3,
            yshift=3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        shown = np.flatnonzero(data.ran)
        colours = [scene.colors[k % len(scene.colors)] for k in range(len(shown))]
        for colour, i in zip(colours, shown, strict=True):
            rate, error = data.rates[i], 1.96 * data.errors[i]
            scene.band(x, rate - error, rate + error, colour, opacity=0.18)
            fig.add_scatter(
                x=x,
                y=rate,
                mode="lines+markers",
                line={"color": colour, "width": 2},
                marker={"size": 7},
                name=str(data.tests[i]),
                customdata=error,
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>%{x}<br>rejects %{y:.1%} "
                    "(± %{customdata:.1%})<extra></extra>"
                ),
                showlegend=False,
            )
        fig.update_yaxes(range=[-0.02, 1.04], title_text=label("viz.label.rr_y", scene.lang))
        span = float(np.max(x) - np.min(x)) or 1.0
        fig.update_xaxes(
            range=[float(np.min(x)) - 0.2 * span, float(np.max(x)) + 0.2 * span],
            title_text=label(f"viz.label.rr_x_{data.scenario}", scene.lang),
        )
        scene.end_labels(x, [data.rates[i] for i in shown], [data.tests[i] for i in shown], colours)
        skipped = [data.tests[i] for i in range(len(data.tests)) if not data.ran[i]]
        fig.add_annotation(
            text=label(
                "viz.label.rr_note",
                scene.lang,
                units=data.n_units,
                total=data.n_units_total,
                skipped=label("viz.label.rr_skipped", scene.lang, names=", ".join(skipped))
                if skipped
                else "",
            ),
            xref="x domain",
            yref="y domain",
            x=0.01,
            y=0.97,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        items = []
        for i in shown:
            size = float(data.size[i])
            flag = ""
            if np.isfinite(size) and abs(size - data.level) > data.band:
                flag = label(
                    "viz.label.rr_above" if size > data.level else "viz.label.rr_below",
                    scene.lang,
                )
            items.append(
                label(
                    "viz.label.rr_size_item",
                    scene.lang,
                    test=data.tests[i],
                    size=100 * size,
                    flag=flag,
                )
            )
        headline = label(
            "viz.label.rr_title",
            scene.lang,
            level=percent,
            reps=data.replications,
            units=data.n_units,
            periods=data.n_periods,
        )
        scene.default_title = (
            f"{headline}\n{label('viz.label.rr_size', scene.lang, tests='; '.join(items))}"
        )
        return fig


__all__ = ["rejection_rates"]
