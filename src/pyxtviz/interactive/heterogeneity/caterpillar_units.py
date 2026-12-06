"""``caterpillar_units``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.caterpillar_units`: the computation is the same
(``pyxtviz.data.caterpillar_units``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.caterpillar_units import LEVEL
from pyxtviz.data.heterogeneity.caterpillar_units import caterpillar_units as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.heterogeneity.caterpillar_units import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("caterpillar_units")
def caterpillar_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    level: float = LEVEL,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the mean of each unit with its interval, the units ranked by mean.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 100).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the dotted line is named on the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or another option is invalid.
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
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            level=level,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = data.order.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.3 + 0.2 * min(k, 60)) * PIXELS_PER_INCH), extra=0
        )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        rows = np.arange(k)
        codes = [int(code) for code in data.order]
        names = [str(u) for u in data.labels]
        has_interval = np.isfinite(data.low)
        scene.vline(float(data.overall_mean), theme.ink, dash="dot", width=1.0)
        groups: list[tuple[int | None, list[int]]] = [
            (None, [i for i, code in enumerate(codes) if code not in marked])
        ]
        groups += [
            (rank, [i for i, code in enumerate(codes) if marked.get(code) == rank])
            for rank in range(len(marked))
        ]
        for rank, members in groups:
            if not members:
                continue
            colour = scene.colors[0 if rank is None else (1 + rank) % len(scene.colors)]
            at = np.array(members)
            fig.add_scatter(
                x=data.mean[at],
                y=rows[at],
                mode="markers",
                marker={
                    "color": colour,
                    "size": 7,
                    "line": {"color": theme.background, "width": 1},
                },
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": np.where(has_interval[at], data.high[at] - data.mean[at], 0.0),
                    "arrayminus": np.where(has_interval[at], data.mean[at] - data.low[at], 0.0),
                    "color": colour,
                    "thickness": 1.5,
                    "width": 0,
                },
                text=[names[i] for i in members],
                customdata=np.column_stack([data.low[at], data.high[at]]),
                hovertemplate=(
                    "<b>%{text}</b><br>mean %{x:.4g}"
                    "<br>[%{customdata[0]:.4g}, %{customdata[1]:.4g}]<extra></extra>"
                ),
                name=names[members[0]] if rank is not None else "",
                showlegend=False,
            )
        if k <= _NAMED_UP_TO:
            shown = list(range(k))
        else:  # too many to name: only the highlighted ones
            shown = [i for i, code in enumerate(codes) if code in marked]
        fig.update_yaxes(
            range=[k - 0.5, -1.3],  # the highest mean on top, a free row above for the note
            tickmode="array",
            tickvals=shown,
            ticktext=[names[i] for i in shown],
            showgrid=False,
            title_text=label("viz.label.cu_units", scene.lang),
        )
        fig.update_xaxes(title_text=data.variable)
        fig.add_annotation(
            x=float(data.overall_mean),
            y=-0.95,
            text=label("viz.label.cu_overall", scene.lang),
            showarrow=False,
            font={"color": theme.muted, "size": 11},
        )
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.06,
        )
        scene.default_title = label(
            "viz.label.cu_title", scene.lang, name=data.variable, level=100 * data.level
        )
        return fig


__all__ = ["caterpillar_units"]
