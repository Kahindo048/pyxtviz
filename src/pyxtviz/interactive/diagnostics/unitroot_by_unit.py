"""``unitroot_by_unit``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.unitroot_by_unit`: the computation is the same
(``pyxtviz.data.unitroot_by_unit``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.unitroot_by_unit import DEFAULT_LAGS
from pyxtviz.data.diagnostics.unitroot_by_unit import unitroot_by_unit as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.unitroot_by_unit import _NAMED_UP_TO, _number
from pyxtviz.style.labels import label, p_text, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("unitroot_by_unit")
def unitroot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = DEFAULT_LAGS,
    deterministics: Literal["constant", "trend", "drift"] = "constant",
    level: float = 0.05,
    sort: Literal["statistic", "unit"] = "statistic",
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
    """Draw the Dickey-Fuller statistic of each unit, and which units reject a unit root.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        Numeric column; when omitted, the first numeric variable that changes over time.
    lags
        Lagged differences in each unit's regression (default 1).
    deterministics
        ``"constant"`` (default), ``"trend"`` or ``"drift"``.
    level
        Level of the decision of each unit, strictly between 0 and 1 (default 0.05).
    sort
        ``"statistic"`` (default: the most negative statistic first) or ``"unit"`` (the order of
        the panel).
    units
        Labels of the units to test instead of all of them, or one of ``"top"``, ``"bottom"``
        and ``"most_varying"``.
    sample
        Units tested when the panel has more (a random sample fixed by ``seed``; default 100).
    seed
        Seed of the sample.
    highlight
        Labels of units whose names are written in colour on the axis.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour marks the units
        that reject.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` to leave out the key of the two kinds of dot (default: shown).

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` or ``level`` is invalid, or ``panel`` is not a ``PanelData``.
    DataError
        If a series is too short or has gaps for the regression.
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
            deterministics=deterministics,
            level=level,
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
            round(min(14.0, max(theme.panel_height, 1.6 + 0.2 * n)) * PIXELS_PER_INCH), extra=0
        )
        rows = np.arange(n)
        strong = scene.colors[0]
        rejects = np.asarray(data.rejects, dtype=bool)
        names = [str(unit) for unit in data.labels]
        left = float(np.min(data.statistic)) - 0.5
        xs: list[float | None] = []
        ys: list[float | None] = []
        for row, value in zip(rows, data.statistic, strict=True):
            xs += [left, float(value), None]
            ys += [float(row), float(row), None]
        fig.add_scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": theme.grid, "width": 1.2},
            hoverinfo="skip",
            showlegend=False,
        )
        size = 8 if n <= 40 else 6 if n <= 100 else 4
        for flag in (True, False):
            at = np.flatnonzero(rejects == flag)
            fig.add_scatter(
                x=data.statistic[at],
                y=rows[at],
                mode="markers",
                marker={
                    "size": size,
                    "color": strong if flag else theme.background,
                    "line": {"color": strong if flag else theme.muted, "width": 1.5},
                },
                text=[names[i] for i in at],
                hovertemplate=(
                    "<b>%{text}</b><br>statistic %{x:.4g}<br>"
                    + ("rejects" if flag else "keeps")
                    + " the unit root<extra></extra>"
                ),
                showlegend=False,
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
            title_text=label("viz.label.urbu_units", scene.lang),
        )
        fig.update_xaxes(
            range=[left, float(np.max(data.statistic)) + 0.1 * (np.ptp(data.statistic) or 1.0)],
            title_text=label(
                "viz.label.urbu_xlabel",
                scene.lang,
                lags=data.lags,
                deterministics=label(f"viz.label.urbu_det_{data.deterministics}", scene.lang),
            ),
        )
        if legend is not False:
            for name, colour, edge in (
                (
                    label(
                        "viz.label.urbu_reject", scene.lang, level=_number(data.level, scene.lang)
                    ),
                    strong,
                    strong,
                ),
                (label("viz.label.urbu_keep", scene.lang), theme.background, theme.muted),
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
                legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.14},
            )
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            label("viz.label.urbu_untested", scene.lang, n=data.n_untested)
            if data.n_untested
            else "",
        ]
        scene.corner_note("; ".join(text for text in notes if text))
        scene.default_title = label(
            "viz.label.urbu_title",
            scene.lang,
            name=data.variable,
            k=data.n_reject,
            n=n,
            pct=f"{100 * data.level:g}",
            p=p_text(data.combined_pvalue),
        )
        return fig


__all__ = ["unitroot_by_unit"]
