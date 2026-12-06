"""``spells_gantt``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.spells_gantt`: the computation is the same
(``pyxtviz.data.spells_gantt``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.spells_gantt import spells_gantt as compute
from pyxtviz.draw.time_axis import time_step, time_values
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.events.spells_gantt import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("spells_gantt")
def spells_gantt(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    sort: str = "start",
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
    """Draw the spells of a state of each unit as a Gantt chart.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete column (at most 50 distinct values), typically a 0/1 indicator; when omitted,
        the first numeric variable that changes over time.
    state
        The value whose spells are drawn (default: the largest value of the variable).
    sort
        ``"start"`` (default: the earliest first period in the state first), ``"time"`` (the most
        time in the state first) or ``"unit"`` (the order of the panel).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 40).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the bars need no key.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` is invalid, the variable is not discrete, ``state`` is not one of its values
        or no unit drawn is ever in the state.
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
            state=state,
            sort=sort,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        k = data.n_units
        scene.height_for_rows(
            round(max(theme.panel_height, 1.5 + 0.16 * min(k, 80)) * PIXELS_PER_INCH), extra=0
        )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        last = data.spell_start + data.spell_length - 1
        step = time_step(calendar, [*data.spell_start, *last])
        left = time_values(calendar, data.spell_start)
        right = time_values(calendar, last)
        right = (
            right + np.timedelta64(round(step * 86_400_000), "ms")
            if right.dtype.kind == "M"
            else right + step
        )
        names = [str(u) for u in data.labels]
        groups: dict[int | None, list[tuple[Any, Any, str]]] = {}
        centres: list[tuple[Any, float, str]] = []
        for i, row in enumerate(data.spell_row):
            code = int(data.order[row])
            rank = marked.get(code)
            groups.setdefault(rank, []).append(
                (
                    [left[i], right[i], right[i], left[i], left[i]],
                    [row - 0.35, row - 0.35, row + 0.35, row + 0.35, row - 0.35],
                    names[row],
                )
            )
            centres.append((left[i], float(row), f"{names[row]}: {data.spell_length[i]} periods"))
        for rank in sorted(groups, key=lambda r: -1 if r is None else r):
            colour = scene.colors[0 if rank is None else (1 + rank) % len(scene.colors)]
            xs, ys, who = join_lines(groups[rank])
            fig.add_scatter(
                x=xs,
                y=ys,
                mode="lines",
                fill="toself",
                fillcolor=colour,
                line={"color": colour, "width": 0},
                hoverinfo="skip",
                name="" if rank is None else names[0],
                showlegend=False,
            )
        fig.add_scatter(
            x=[c[0] for c in centres],
            y=[c[1] for c in centres],
            mode="markers",
            marker={"size": 8, "opacity": 0},
            text=[c[2] for c in centres],
            hovertemplate="%{text}<br>from %{x}<extra></extra>",
            showlegend=False,
        )
        shown = (
            list(range(k))
            if k <= _NAMED_UP_TO
            else [i for i, code in enumerate(data.order) if int(code) in marked]
        )
        fig.update_yaxes(
            range=[k - 0.5, -0.5],
            tickmode="array",
            tickvals=shown,
            ticktext=[names[i] for i in shown],
            showgrid=False,
            title_text=label(f"viz.label.sg_units_{sort}", scene.lang),
        )
        fig.update_xaxes(title_text=panel.time_name)
        never = k - data.n_units_in_state
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            label("viz.label.sg_never", scene.lang, n=never, total=k) if never else "",
        ]
        scene.note("; ".join(text for text in notes if text), y=1.06)
        scene.default_title = label(
            "viz.label.sg_title", scene.lang, name=data.variable, state=f"{data.state:g}"
        )
        return fig


__all__ = ["spells_gantt"]
