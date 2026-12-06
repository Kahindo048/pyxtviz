"""``residual_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.residual_by_unit`: the computation is the same
(``pyxtviz.data.residual_by_unit``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.residual_by_unit import residual_by_unit as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.residual_by_unit import _NAMED_UP_TO
from pyxtviz.style.labels import label, p_text, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("residual_by_unit")
def residual_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = True,
    sort: str = "sd",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the spread of the residuals of each unit and test that it is the same.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals before the test (default), as in the
        residuals of a fixed-effects fit; ``False`` uses the column as it is.
    sort
        ``"sd"`` (default: the largest standard deviation first) or ``"unit"`` (the order of the
        panel).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.  The test always uses every unit.
    sample
        Units drawn when more are tested (a random sample fixed by ``seed``; default 60).
    seed
        Seed of the sample.
    highlight
        Labels of units to name in colour.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the dots.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the dashed line is named on the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` is invalid, fewer than two units have residuals, or the test is not defined.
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
            within=within,
            sort=sort,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        n = data.n_units
        scene.height_for_rows(
            round(min(14.0, max(theme.panel_height, 1.6 + 0.13 * n)) * PIXELS_PER_INCH), extra=0
        )
        rows = np.arange(n)
        colour = scene.colors[0]
        names = [str(u) for u in data.labels]
        xs: list[float | None] = []
        ys: list[float | None] = []
        for row, value in zip(rows, data.sd, strict=True):
            xs += [float(data.overall_sd), float(value), None]
            ys += [float(row), float(row), None]
        fig.add_scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": theme.grey, "width": 1.4},
            hoverinfo="skip",
            showlegend=False,
        )
        fig.add_scatter(
            x=data.sd,
            y=rows,
            mode="markers",
            marker={"color": colour, "size": 8 if n <= 40 else 6},
            text=names,
            customdata=np.column_stack([data.n_obs, data.contribution]),
            hovertemplate=(
                "<b>%{text}</b><br>sd %{x:.4g}<br>%{customdata[0]} observations"
                "<br>contribution to the test %{customdata[1]:.3g}<extra></extra>"
            ),
            showlegend=False,
        )
        scene.vline(float(data.overall_sd), theme.ink, dash="dash", width=1.5)
        fig.add_annotation(
            text=label("viz.label.rbu_overall", scene.lang, value=data.overall_sd),
            x=float(data.overall_sd),
            y=0.0,
            xref="x",
            yref="y domain",
            xanchor="left",
            yanchor="bottom",
            xshift=4,
            yshift=4,
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        if n <= _NAMED_UP_TO:
            bold = {int(code): i for i, code in enumerate(data.highlight.tolist())}
            ticks = []
            for position, name in enumerate(names):
                if position in bold:
                    shade = scene.colors[(1 + bold[position]) % len(scene.colors)]
                    ticks.append(f'<span style="color:{shade}"><b>{name}</b></span>')
                else:
                    ticks.append(name)
            fig.update_yaxes(tickmode="array", tickvals=list(rows), ticktext=ticks)
        else:
            fig.update_yaxes(showticklabels=False)
        fig.update_yaxes(
            range=[n - 0.5, -0.5],
            showgrid=False,
            title_text=label(
                "viz.label.rbu_units_sd" if sort == "sd" else "viz.label.rbu_units", scene.lang
            ),
        )
        fig.update_xaxes(rangemode="tozero", title_text=label("viz.label.rbu_xlabel", scene.lang))
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            label("viz.label.rbu_left_out", scene.lang, n=data.n_left_out)
            if data.n_left_out
            else "",
            label("viz.label.rbu_short", scene.lang, t=data.median_t) if data.is_short else "",
        ]
        scene.note("; ".join(text for text in notes if text), y=-0.2)
        scene.default_title = label(
            "viz.label.rbu_title",
            scene.lang,
            name=data.variable,
            g=data.n_tested,
            stat=data.statistic,
            p=p_text(data.pvalue),
        )
        return fig


__all__ = ["residual_by_unit"]
