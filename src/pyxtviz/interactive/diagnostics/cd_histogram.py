"""``cd_histogram``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.cd_histogram`: the computation is the same
(``pyxtviz.data.cd_histogram``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.diagnostics.cd_histogram import cd_histogram as compute
from pyxtviz.interactive._canvas import open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("cd_histogram")
def cd_histogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    min_overlap: int = 3,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the distribution of the correlations between pairs of units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units
        Labels of the units to use instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.
    sample
        Units used when the panel has more (a random sample fixed by ``seed``; default 300).
    seed
        Seed of the sample.
    highlight
        Labels of units whose correlations with the others are marked under the bars, in colour.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars, the
        next ones the highlighted units.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Whether to name the highlighted units in a key (default: yes when there are any).

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``min_overlap`` is invalid, more than 3 000 units are asked for, or fewer than 3 units
        have a value.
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
            min_overlap=min_overlap,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        colour = scene.colors[0]
        bar_width = float(data.edges[1] - data.edges[0])
        fig.add_bar(
            x=data.edges[:-1],
            y=data.counts,
            width=bar_width,
            offset=0,
            marker={"color": with_opacity(colour, 0.85), "line": {"width": 0}},
            customdata=data.edges[1:],
            hovertemplate="%{x:.2f} to %{customdata:.2f}<br>%{y} pairs<extra></extra>",
            showlegend=False,
        )
        top = max(float(np.max(data.counts)), 1.0)
        fig.update_layout(bargap=0)
        fig.update_xaxes(range=[-1, 1], title_text=label("viz.label.cdhist_xlabel", scene.lang))
        fig.update_yaxes(
            range=[-0.07 * top * (1 if data.highlight_labels.size else 0), top * 1.12],
            title_text=label("viz.label.cdhist_ylabel", scene.lang),
        )
        scene.vline(0.0, theme.muted, dash="dot", width=1.2, above=True)
        for i, (name, corr) in enumerate(
            zip(data.highlight_labels, data.highlight_corr, strict=True)
        ):
            shade = scene.colors[(1 + i) % len(scene.colors)]
            seen = corr[np.isfinite(corr)]
            fig.add_scatter(
                x=seen,
                y=np.full(seen.shape, -0.035 * top),
                mode="markers",
                marker={"symbol": "line-ns", "size": 12, "line": {"color": shade, "width": 1.5}},
                name=str(name),
                hovertemplate=f"<b>{name}</b><br>correlation %{{x:.3f}}<extra></extra>",
                showlegend=legend is not False,
            )
        if np.isfinite(data.average):
            scene.vline(float(data.average), theme.ink, width=1.6, above=True)
            fig.add_annotation(
                text=label("viz.label.cdhist_mean", scene.lang, avg=data.average),
                x=float(data.average),
                y=0.97,
                xref="x",
                yref="y domain",
                xanchor="left" if data.average >= 0 else "right",
                yanchor="top",
                xshift=4 if data.average >= 0 else -4,
                showarrow=False,
                font={"color": theme.muted, "size": 11},
            )
        if data.highlight_labels.size and legend is not False:
            fig.update_layout(
                showlegend=True, legend={"x": 0.01, "xanchor": "left", "y": 0.99, "yanchor": "top"}
            )
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            label(
                "viz.label.cdhist_pairs",
                scene.lang,
                used=data.n_pairs,
                total=data.n_possible_pairs,
            )
            if data.n_pairs < data.n_possible_pairs
            else "",
        ]
        scene.corner_note("; ".join(text for text in notes if text))
        if data.n_pairs:
            scene.default_title = label(
                "viz.label.cdhist_title",
                scene.lang,
                name=data.variable,
                avg=data.average,
                cd=data.cd,
                p=data.pvalue,
            )
        else:
            scene.default_title = label(
                "viz.label.cdhist_title_none",
                scene.lang,
                name=data.variable,
                m=data.min_overlap,
            )
        return fig


__all__ = ["cd_histogram"]
