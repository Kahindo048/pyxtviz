"""``small_multiples``, interactive: one panel per unit over the mean of all the units (plotly).

The plotly version of :func:`pyxtviz.small_multiples`: the same computation
(``pyxtviz.data.small_multiples``), the same arguments (``width`` and ``height`` in pixels instead
of ``figsize``; there is no ``ax``).  What the screen adds: the value under the pointer, and zoom
on all the panels at once, since they share their axes.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.dynamics.small_multiples import small_multiples as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go

_HOVER = "<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>"


@register_interactive("small_multiples")
def small_multiples(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    sort: Literal["unit", "mean"] = "unit",
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw one panel per unit of a sample, on common axes, over the mean of all the units.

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
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 16).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour (they are always drawn).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"unit"`` (the order of the panel, default) or ``"mean"`` (highest mean first).
    width, height
        Size in pixels (default: the width of the theme, 144 px per row).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note under the grid names the dashed line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` is not ``"unit"`` or ``"mean"``, or another option is invalid.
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
            sort=sort,
            lang=scene.lang,
        )
        calendar, theme_in_use = panel.calendar, scene.theme
        rows, columns = grid_shape(len(data.lines))
        fig = scene.subplots(
            rows,
            columns,
            shared_xaxes="all",
            shared_yaxes="all",
            subplot_titles=[str(line.label) for line in data.lines],
            horizontal_spacing=0.04,
            vertical_spacing=0.12 / max(rows, 1) * 2,
        )
        scene.height_for_rows(144, extra=100)
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        mean_x = time_values(calendar, data.mean_positions)
        mean_name = label("viz.label.sm_mean", scene.lang)
        for i, line in enumerate(data.lines):
            where = {"row": i // columns + 1, "col": i % columns + 1}
            fig.add_scatter(
                x=mean_x,
                y=data.mean_values,
                mode="lines",
                line={"color": theme_in_use.grey, "width": 1, "dash": "dash"},
                name=mean_name,
                hovertemplate=_HOVER,
                showlegend=False,
                **where,
            )
            colour = (
                scene.colors[(1 + marked[line.code]) % len(scene.colors)]
                if line.code in marked
                else scene.colors[0]
            )
            positions, values = line.broken()
            fig.add_scatter(
                x=time_values(calendar, positions),
                y=values,
                mode="lines",
                line={"color": colour, "width": 1.6},
                name=str(line.label),
                hovertemplate=_HOVER,
                showlegend=False,
                **where,
            )
        fig.update_yaxes(title_text=data.variable, row=1, col=1)
        fig.update_annotations(font={"size": 12, "color": theme_in_use.muted})
        for annotation, line in zip(fig.layout.annotations, data.lines, strict=True):
            if line.code in marked:  # a unit in colour is titled in the same colour
                rank = marked[line.code]
                annotation.font.color = scene.colors[(1 + rank) % len(scene.colors)]
        notes = [mean_name]
        sampled = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
        )
        if sampled:
            notes.append(sampled)
        scene.note("; ".join(notes), y=-0.12)
        scene.default_title = label("viz.label.sm_title", scene.lang, name=data.variable)
        return scene.fig


__all__ = ["small_multiples"]
