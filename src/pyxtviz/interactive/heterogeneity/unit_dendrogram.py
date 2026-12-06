"""``unit_dendrogram``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.unit_dendrogram`: the computation is the same
(``pyxtviz.data.unit_dendrogram``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.unit_dendrogram import unit_dendrogram as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.heterogeneity.unit_dendrogram import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("unit_dendrogram")
def unit_dendrogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 4,
    shape: bool = True,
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
    """Draw the clustering tree of the units by the closeness of their trajectories.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    k
        Clusters cut from the tree, from 1 to 12 (default 4).
    shape
        Standardise each trajectory first, so that the shapes are compared (default ``True``).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units in the tree (default 40).
    seed
        Seed of the random draw.
    highlight
        Labels of units whose name is drawn in bold (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per cluster.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the clusters are told apart by their colour.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``k`` is not from 1 to 12, or fewer than 3 units are observed often enough.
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
            k=k,
            shape=shape,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        n = data.labels.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.3 + 0.2 * min(n, 80)) * PIXELS_PER_INCH), extra=0
        )
        colour_of = {c: scene.colors[(c - 1) % len(scene.colors)] for c in range(1, data.k + 1)}
        rows = (data.icoord - 5.0) / 10.0  # the leaves are at 5, 15, 25...: row 0, 1, 2...
        pieces: dict[int, list[tuple[Any, Any, str]]] = {c: [] for c in range(0, data.k + 1)}
        for y4, d4 in zip(rows, data.dcoord, strict=True):
            middle = int(round(float((y4[0] + y4[3]) / 2)))
            cluster = int(data.cluster[min(max(middle, 0), n - 1)])
            below_cut = float(np.max(d4)) <= data.cut
            name = f"cluster {cluster}" if below_cut else "joined above the cut"
            pieces[cluster if below_cut else 0].append((d4, y4, name))
        for cluster, lines in pieces.items():
            if not lines:
                continue
            xs, ys, names = join_lines(lines)
            fig.add_scatter(
                x=xs,
                y=ys,
                text=names,
                mode="lines",
                line={"color": theme.muted if cluster == 0 else colour_of[cluster], "width": 2},
                hovertemplate="<b>%{text}</b><br>distance %{x:.4g}<extra></extra>",
                name="",
                showlegend=False,
            )
        scene.vline(float(data.cut), theme.ink, dash="dash", width=1.2)
        bold = {int(c) for c in data.selection.highlight.tolist()}
        if n <= _NAMED_UP_TO:
            ticks = []
            for label_, cluster, code in zip(data.labels, data.cluster, data.codes, strict=True):
                text = str(label_)
                if int(code) in bold:
                    text = f"<b>{text}</b>"
                ticks.append(f'<span style="color:{colour_of[int(cluster)]}">{text}</span>')
            fig.update_yaxes(tickmode="array", tickvals=list(range(n)), ticktext=ticks)
        else:
            fig.update_yaxes(showticklabels=False)
        fig.update_yaxes(range=[n - 0.5, -0.5], showgrid=False)
        fig.update_xaxes(
            range=[0, float(np.max(data.dcoord)) * 1.04],
            title_text=label("viz.label.ud_x", scene.lang),
        )
        scene.note(
            label(
                "viz.label.ud_note",
                scene.lang,
                k=data.k,
                what=label(
                    "viz.label.ud_shape" if data.shape else "viz.label.ud_level", scene.lang
                ),
            ),
            y=-0.2,
        )
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.06,
        )
        scene.default_title = label("viz.label.ud_title", scene.lang, name=data.variable)
        return fig


__all__ = ["unit_dendrogram"]
