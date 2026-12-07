"""``test_pvalues``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.test_pvalues`: the computation is the same
(``pyxtviz.data.test_pvalues``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import Lang

from pyxtviz.data.diagnostics.test_pvalues import DEFAULT_MAX_UNITS
from pyxtviz.data.diagnostics.test_pvalues import test_pvalues as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.test_pvalues import _FLOOR
from pyxtviz.style.labels import label, p_text

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("test_pvalues")
def test_pvalues(
    panel: Any,
    variable: str | None = None,
    *,
    tests: Sequence[str] | None = None,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sample_seed: int = 0,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the p-value of several panel tests on one variable.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A numeric column; when omitted, the first numeric variable that changes over time.
    tests
        Names of the tests to run, in the order drawn (default: the unit-root tests that take one
        variable, then the tests of cross-sectional dependence); any test of ``list_tests()``
        whose ``inputs`` is ``"panel"``.
    level
        Level of the decision of each test, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Run the tests on a reproducible sample of this many units when the panel has more
        (default 200).
    sample_seed
        Seed of that sample.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the tests that
        reject.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Whether to show the key of the two kinds of dot (default: yes).

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``level``, ``tests`` or ``max_units`` is invalid, ``panel`` is not a ``PanelData``, or no
        test could be run.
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
            tests=tests,
            level=level,
            lags=lags,
            max_units=max_units,
            sample_seed=sample_seed,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        n = len(data.names)
        scene.height_for_rows(
            round(max(theme.panel_height, 1.5 + 0.58 * n) * PIXELS_PER_INCH), extra=0
        )
        strong = scene.colors[0]
        fig.add_shape(
            type="rect",
            xref="x",
            yref="y domain",
            x0=_FLOOR,
            x1=data.level,
            y0=0,
            y1=1,
            fillcolor=theme.grid,
            opacity=0.6,
            line={"width": 0},
            layer="below",
        )
        scene.vline(float(data.level), theme.ink, dash="dash", width=1.4)
        fig.add_annotation(
            text=label("viz.label.tp_level", scene.lang, pct=100 * data.level),
            x=float(np.log10(data.level)),
            y=1.0,
            xref="x",
            yref="y domain",
            xanchor="left",
            yanchor="top",
            xshift=3,
            yshift=-3,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        for i in range(n):
            if data.ran[i]:
                p = float(data.pvalue[i])
                rejects = bool(data.rejects[i])
                fig.add_scatter(
                    x=[max(p, _FLOOR)],
                    y=[i - 0.12],
                    mode="markers+text",
                    marker={
                        "size": 12,
                        "color": strong if rejects else theme.background,
                        "line": {"color": strong if rejects else theme.muted, "width": 2},
                    },
                    text=[f"p {p_text(p)}"],
                    textposition="middle right" if p < 0.3 else "middle left",
                    textfont={"color": theme.ink, "size": 11},
                    customdata=[[float(data.statistic[i]), p]],
                    hovertemplate=(
                        f"<b>{data.names[i]}</b><br>statistic %{{customdata[0]:.4g}}"
                        "<br>p-value %{customdata[1]:.3g}<extra></extra>"
                    ),
                    showlegend=False,
                )
                text = label("viz.label.tp_null", scene.lang, null=data.nulls[i])
            else:
                text = label("viz.label.tp_not_run", scene.lang, reason=data.reasons[i])
            fig.add_annotation(
                text=text,
                xref="x domain",
                yref="y",
                x=0.01,
                y=i + 0.3,
                xanchor="left",
                yanchor="middle",
                showarrow=False,
                font={"color": theme.muted, "size": 10},
            )
        fig.update_xaxes(
            type="log",
            range=[float(np.log10(_FLOOR)), float(np.log10(1.6))],
            tickmode="array",
            tickvals=[_FLOOR, 1e-3, 1e-2, 1e-1, 1.0],
            ticktext=[f"{v:g}" for v in (_FLOOR, 1e-3, 1e-2, 1e-1, 1.0)],
            title_text=label("viz.label.tp_xlabel", scene.lang),
        )
        fig.update_yaxes(
            range=[n - 0.45, -0.6],
            tickmode="array",
            tickvals=list(range(n)),
            ticktext=list(data.names),
            showgrid=False,
        )
        if legend is not False:
            for name, colour, edge in (
                (label("viz.label.tp_reject", scene.lang, pct=100 * data.level), strong, strong),
                (label("viz.label.tp_keep", scene.lang), theme.background, theme.muted),
            ):
                fig.add_scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    marker={"size": 11, "color": colour, "line": {"color": edge, "width": 2}},
                    name=name,
                    hoverinfo="skip",
                )
            fig.update_layout(
                showlegend=True,
                legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.16},
            )
        notes = [
            label(
                "viz.label.tp_units",
                scene.lang,
                shown=data.selection.n_shown,
                total=data.selection.n_total,
                seed=data.selection.seed,
            )
            if data.selection.is_partial
            else "",
            label("viz.label.tp_failed", scene.lang, n=n - data.n_run) if data.n_run < n else "",
        ]
        note = "; ".join(text for text in notes if text)
        headline = label(
            "viz.label.tp_title",
            scene.lang,
            name=data.variable,
            k=data.n_reject,
            n=data.n_run,
            pct=100 * data.level,
        )
        scene.default_title = "\n".join([headline, note]) if note else headline
        return fig


__all__ = ["test_pvalues"]
