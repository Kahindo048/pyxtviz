"""``units_timeline``, interactive: the observed life of each unit as a Gantt chart (plotly).

The plotly version of :func:`pyxtviz.units_timeline`: the same computation
(``pyxtviz.data.units_timeline``), the same arguments (``width`` and ``height`` in pixels instead
of ``figsize``; there is no ``ax``).  What the screen adds: the unit and the first and last period
of a bar when the pointer is over it, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.units_timeline import units_timeline as compute
from pyxtviz.draw.time_axis import time_step, time_values
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.structure.units_timeline import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go

_MILLISECONDS_PER_DAY = 86_400_000


@register_interactive("units_timeline")
def units_timeline(
    panel: ExtendedPanelLike,
    *,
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
    """Draw the runs of consecutive periods in which each unit is observed.

    Parameters
    ----------
    panel
        The declared panel.
    units
        ``None`` for a sample, or a list of unit labels (this figure has no variable to rank the
        units by).
    sample
        Number of units to draw (default 40).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in colour (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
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
        Accepted for uniformity; the units are named on the left.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the time window holds no observation or a unit asked for is not in the panel.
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
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        calendar, k = panel.calendar, data.n_units
        scene.height_for_rows(
            round(max(scene.theme.panel_height, 1.3 + 0.16 * min(k, 80)) * PIXELS_PER_INCH),
            extra=0,
        )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = scene.colors
        face = [
            colours[(1 + marked[int(code)]) % len(colours)] if int(code) in marked else colours[0]
            for code in data.order
        ]
        last = data.segment_start + data.segment_length - 1
        step = time_step(calendar, [*data.segment_start, *last])
        start, end = time_values(calendar, data.segment_start), time_values(calendar, last)
        if start.dtype.kind == "M":  # a bar is as long as its periods, in milliseconds
            length = (end - start) / np.timedelta64(1, "ms") + step * _MILLISECONDS_PER_DAY
        else:
            length = end - start + step
        names = [str(unit) for unit in data.labels]
        scene.fig.add_bar(
            y=[names[r] for r in data.segment_row],
            x=length,
            base=start,
            orientation="h",
            marker={"color": [face[r] for r in data.segment_row], "line": {"width": 0}},
            customdata=np.column_stack(
                [calendar.labels(data.segment_start), calendar.labels(last)]
            ),
            hovertemplate="<b>%{y}</b><br>%{customdata[0]} – %{customdata[1]}<extra></extra>",
            showlegend=False,
        )
        scene.fig.update_layout(bargap=0.3)
        named = (
            names
            if k <= _NAMED_UP_TO
            else [names[i] for i, c in enumerate(data.order) if int(c) in marked]
        )
        scene.fig.update_yaxes(
            type="category",
            categoryorder="array",
            categoryarray=names,
            autorange="reversed",
            showgrid=False,
            tickmode="array",
            tickvals=named,
            tickfont={"size": 9 if k > 24 else 12},
            title_text=label("viz.label.ut_units", scene.lang),
        )
        scene.fig.update_xaxes(title_text=panel.time_name)
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            )
        )
        scene.default_title = label("viz.label.ut_title", scene.lang)
        return scene.fig


__all__ = ["units_timeline"]
