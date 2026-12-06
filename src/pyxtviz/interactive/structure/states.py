"""``states``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.states`: the computation is the same
(``pyxtviz.data.states``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.states import ABSENT, MISSING
from pyxtviz.data.structure.states import states as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.structure.states import NEUTRAL
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("states")
def states(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["first_change", "unit"] = "first_change",
    max_states: int = 8,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw one cell per (unit, period) coloured by the state of ``variable``.

    Cells where the unit has no row are in the colour of the page and cells where the value is
    missing are light grey, so that a missing treatment status is never mistaken for an untreated
    unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete numeric variable (a 0/1 treatment, a regime...); when omitted, the first
        numeric variable that changes over time.
    sort
        ``"first_change"`` (default) puts the units that change state earliest at the top, which
        shows the timing of a staggered treatment; ``"unit"`` keeps the order of the units.
    max_states
        Refuse a variable with more distinct values.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title (the variable and the units that change state), a
        text, or ``""`` for none.
    legend
        ``False`` removes the legend of the states.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` or ``max_states`` is invalid, or the variable has more than ``max_states``
        distinct values.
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
        data = compute(panel, variable, sort=sort, max_states=max_states, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        scene.height_for_rows(round(1.1875 * theme.panel_height * PIXELS_PER_INCH), extra=0)
        k = data.states.size
        absent_colour, missing_colour = theme.background, theme.grid
        state_colours = [NEUTRAL, *(scene.colors[i % len(scene.colors)] for i in range(k))][:k]
        colours = [absent_colour, missing_colour, *state_colours]
        n_colours = len(colours)
        scale: list[list[Any]] = []
        for i, colour in enumerate(colours):  # one flat band of the scale for each code
            scale += [[i / n_colours, colour], [(i + 1) / n_colours, colour]]
        names = {MISSING: label("viz.label.states_missing", scene.lang)}
        names[ABSENT] = label("viz.label.states_absent", scene.lang)
        values = [f"{v:g}" for v in data.states]
        meaning = np.array(
            [
                [names.get(int(v), values[int(v)] if int(v) >= 0 else "") for v in row]
                for row in data.grid
            ],
            dtype=object,
        )
        periods = [str(p) for p in calendar.labels(data.positions)]
        units = [str(unit) for unit in data.labels]
        fig.add_heatmap(
            z=data.grid + 2.5,
            x=periods,
            y=units,
            zmin=0,
            zmax=n_colours,
            colorscale=scale,
            showscale=False,
            customdata=meaning,
            hovertemplate="%{y}<br>%{x}<br>%{customdata}<extra></extra>",
        )
        entries = [(state_colours[i], values[i]) for i in range(k)]
        if (data.grid == MISSING).any():
            entries.append((missing_colour, label("viz.label.states_missing", scene.lang)))
        if (data.grid == ABSENT).any():
            entries.append((absent_colour, label("viz.label.states_absent", scene.lang)))
        for colour, text in entries:  # the key: one square per state
            fig.add_scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker={
                    "symbol": "square",
                    "size": 11,
                    "color": colour,
                    "line": {"color": theme.muted, "width": 1},
                },
                name=text,
                showlegend=True,
            )
        fig.update_layout(
            showlegend=True,
            legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.18},
        )
        step = max(1, -(-len(periods) // 8))
        fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=periods[::step],
            showgrid=False,
            title_text=panel.time_name,
        )
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            showticklabels=len(units) <= 40,
            tickfont={"size": 9},
            title_text=label("viz.label.states_units", scene.lang),
        )
        scene.default_title = f"{data.variable}: " + label(
            "viz.label.states_changing", scene.lang, n=data.n_changing, units=len(units)
        )
        return fig


__all__ = ["states"]
