"""``cd_heatmap``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.cd_heatmap`: the computation is the same
(``pyxtviz.data.cd_heatmap``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data._summaries import reduce_grid
from pyxtviz.data._unit_pairs import MIN_OVERLAP
from pyxtviz.data.diagnostics.cd_heatmap import cd_heatmap as compute
from pyxtviz.draw.heat import MAX_COLUMNS, MAX_ROWS
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.diagnostics.cd_heatmap import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("cd_heatmap")
def cd_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["unit", "correlation"] = "unit",
    min_overlap: int = MIN_OVERLAP,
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
    """Draw the correlation between every two units, and the CD statistic of Pesaran.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    sort
        ``"unit"`` (default: the order of the panel) or ``"correlation"`` (the units most
        correlated with the others first).
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units
        Labels of the units to draw instead of all of them, or one of ``"top"``, ``"bottom"``
        and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 60; at
        most 3 000 in all, the map having the square of that many cells).
    seed
        Seed of the sample.
    highlight
        Labels of units whose names are written in colour on the axes.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette; its diverging scale (blue to vermilion) is the colour of the map.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` or ``min_overlap`` is invalid, more than 3 000 units are asked for, or fewer
        than 3 units have a value.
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
            sort=sort,
            min_overlap=min_overlap,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        side = 1.15 * theme.panel_height
        scene.height_for_rows(round(side * PIXELS_PER_INCH), extra=0)
        n = data.n_units
        corr = np.asarray(data.corr, dtype=float)
        reduced = reduce_grid(corr, MAX_ROWS, MAX_COLUMNS, "mean")
        units = [str(unit) for unit in data.labels]
        block = reduced.row_block
        names = [
            units[i] if block == 1 else f"{units[i]} … {units[min(i + block, len(units)) - 1]}"
            for i in range(0, len(units), block)
        ]
        scene.plot_background = theme.grid  # a pair that overlaps too little
        fig.add_heatmap(
            z=reduced.values,
            x=names,
            y=names,
            zmin=-1.0,
            zmax=1.0,
            colorscale=scene.diverging_colorscale,
            hoverongaps=False,
            hovertemplate="%{y} × %{x}<br>correlation %{z:.3f}<extra></extra>",
            xgap=0,
            ygap=0,
            colorbar={
                "title": {
                    "text": label("viz.label.cdh_bar", scene.lang),
                    "font": {"color": theme.muted},
                },
                "outlinewidth": 0,
                "thickness": 14,
                "len": 0.85,
            },
        )
        fig.update_xaxes(type="category", showgrid=False, constrain="domain")
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            scaleanchor="x",
            constrain="domain",
        )
        if n <= _NAMED_UP_TO:
            bold = {int(row): i for i, row in enumerate(data.highlight.tolist())}
            ticks = []
            for row, name in enumerate(units):
                if row in bold:
                    colour = scene.colors[(1 + bold[row]) % len(scene.colors)]
                    ticks.append(f'<span style="color:{colour}"><b>{name}</b></span>')
                else:
                    ticks.append(name)
            fig.update_xaxes(tickmode="array", tickvals=units, ticktext=ticks, tickangle=-90)
            fig.update_yaxes(tickmode="array", tickvals=units, ticktext=ticks)
        else:
            fig.update_xaxes(showticklabels=False)
            fig.update_yaxes(showticklabels=False)
        fig.update_yaxes(
            title_text=label(
                "viz.label.cdh_axis_sorted" if sort == "correlation" else "viz.label.cdh_axis",
                scene.lang,
            )
        )
        dependence = data.dependence
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            label(
                "viz.label.cdh_pairs",
                scene.lang,
                used=dependence.n_pairs,
                total=data.n_possible_pairs,
            )
            if dependence.n_pairs < data.n_possible_pairs
            else "",
        ]
        scene.note("; ".join(text for text in notes if text), y=-0.04 if n > _NAMED_UP_TO else -0.2)
        if dependence.n_pairs:
            scene.default_title = label(
                "viz.label.cdh_title",
                scene.lang,
                name=data.variable,
                avg=dependence.average,
                cd=dependence.cd,
                p=dependence.pvalue,
            )
        else:
            scene.default_title = label(
                "viz.label.cdh_title_none",
                scene.lang,
                name=data.variable,
                m=dependence.min_overlap,
            )
        return fig


__all__ = ["cd_heatmap"]
