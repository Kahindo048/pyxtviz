"""``lines``, interactive: the trajectory of each unit, with the mean by period (plotly).

The plotly version of :func:`pyxtviz.lines`: the same computation (``pyxtviz.data.lines``), the
same arguments (``width`` and ``height`` in pixels instead of ``figsize``; there is no ``ax``), the
same look through the theme.  What the screen adds: the name of a unit and its value when the
pointer is over a line, zoom, and a legend that hides or shows a line.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.lines import LinesData
from pyxtviz.data.dynamics.lines import lines as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import Scene, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go

_HOVER = "<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>"


@register_interactive("lines")
def lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    mean: bool = True,
    panels: bool = False,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the trajectory of each unit of a reproducible sample, with zoom and hover.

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
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 12).
        Called ``n_units`` before: that name still works.
    seed
        Seed of the sample.
    highlight
        Labels of up to three units drawn in colour and named at the end of their line; the
        others are grey.  A highlighted unit is always drawn.
    time
        Part of the calendar to draw: ``(start, end)``, either end ``None``, or a list of periods.
    mean
        Add the mean by period of all the units of the panel (not only of those drawn).
    panels
        One small panel per unit instead of superimposed lines.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        ``None`` for the lines named directly, ``True`` to add a legend that hides and shows them.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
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
            lang=scene.lang,
        )
        if panels:
            _draw_panels(scene, panel, data)
        else:
            _draw_superimposed(scene, panel, data, mean, bool(legend))
        return scene.fig


def _note(scene: Scene, data: LinesData) -> None:
    scene.note(
        sample_note(data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang)
    )


def _draw_superimposed(
    scene: Scene, panel: ExtendedPanelLike, data: LinesData, mean: bool, legend: bool
) -> None:
    theme, calendar, fig = scene.theme, panel.calendar, scene.fig
    colours = scene.colors[:3]
    marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
    for line in data.lines:
        positions, values = line.broken()
        x = time_values(calendar, positions)
        if line.code in marked:
            colour = colours[marked[line.code] % len(colours)]
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                name=str(line.label),
                line={"color": colour, "width": 2.4},
                hovertemplate=_HOVER,
                showlegend=legend,
                legendgroup=str(line.label),
            )
            scene.end_label(x, values, str(line.label), colour)
        else:
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                name=str(line.label),
                line={"color": theme.grey, "width": 1.2},
                opacity=0.55,
                hovertemplate=_HOVER,
                showlegend=legend,
                legendgroup=str(line.label),
            )
    if mean:
        x = time_values(calendar, data.mean_positions)
        name = label("viz.label.lines_mean", scene.lang)
        fig.add_scatter(
            x=x,
            y=data.mean_values,
            mode="lines",
            name=name,
            line={"color": theme.ink, "width": 2.6, "dash": "dash"},
            hovertemplate=_HOVER,
            showlegend=legend,
        )
    fig.update_xaxes(title_text=panel.time_name)
    fig.update_yaxes(title_text=data.variable)
    _note(scene, data)


def _draw_panels(scene: Scene, panel: ExtendedPanelLike, data: LinesData) -> None:
    calendar = panel.calendar
    n = len(data.lines)
    rows, columns = grid_shape(n)
    fig = scene.subplots(
        rows,
        columns,
        shared_xaxes="all",
        shared_yaxes="all",
        subplot_titles=[str(line.label) for line in data.lines],
        horizontal_spacing=0.04,
        vertical_spacing=0.12 / max(rows, 1) * 2,
    )
    scene.height_for_rows(150)
    for i, line in enumerate(data.lines):
        positions, values = line.broken()
        fig.add_scatter(
            x=time_values(calendar, positions),
            y=values,
            mode="lines",
            name=str(line.label),
            line={"color": scene.colors[0], "width": 1.6},
            hovertemplate=_HOVER,
            showlegend=False,
            row=i // columns + 1,
            col=i % columns + 1,
        )
    fig.update_yaxes(title_text=data.variable, row=1, col=1)
    fig.update_annotations(font={"size": 12, "color": scene.theme.muted})
    _note(scene, data)


__all__ = ["lines"]
