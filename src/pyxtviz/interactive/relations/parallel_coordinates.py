"""``parallel_coordinates``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.parallel_coordinates`: the computation is the same
(``pyxtviz.data.parallel_coordinates``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.relations.parallel_coordinates import parallel_coordinates as compute
from pyxtviz.interactive._canvas import HOVER_TEXT, WEBGL_FROM, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("parallel_coordinates")
def parallel_coordinates(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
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
    """Draw one line per unit through its standardised mean on each variable.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two numeric variables; when omitted, the first numeric variables that change over
        time (at most six).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"`` (ranked by the first variable).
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
        Name of a palette, a list of colours or a ``Palette``; the colours of the highlighted units.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the highlighted units are named at the end of their line.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If fewer than two variables are given, or a variable has the same mean in every unit.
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
            variables,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = len(data.names)
        names = [str(n) for n in data.names]
        codes = data.selection.codes.tolist()
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        grey_x, grey_y, grey_text = join_lines(
            (names, data.z[row], str(data.labels[row]))
            for row, code in enumerate(codes)
            if code not in marked
        )
        for position in range(k):
            scene.vline(names[position], theme.muted, width=0.8)
        scene.hline(0.0, theme.ink, dash="dot", width=0.8)
        if grey_x:
            trace = fig.add_scattergl if len(grey_x) >= WEBGL_FROM else fig.add_scatter
            trace(
                x=grey_x,
                y=grey_y,
                text=grey_text,
                mode="lines",
                line={"color": theme.grey, "width": 1},
                opacity=0.5,
                hovertemplate=HOVER_TEXT,
                name="",
                showlegend=False,
            )
        for row, code in enumerate(codes):
            if code not in marked:
                continue
            colour = scene.colors[(1 + marked[code]) % len(scene.colors)]
            text = str(data.labels[row])
            fig.add_scatter(
                x=names,
                y=data.z[row],
                mode="lines+markers",
                line={"color": colour, "width": 2.2},
                marker={"size": 6},
                text=[text] * k,
                hovertemplate=HOVER_TEXT,
                name=text,
                showlegend=False,
            )
            scene.end_label(names, data.z[row], text, colour)
        fig.update_xaxes(range=[-0.3, k - 1 + 0.3], showgrid=False, type="category")
        fig.update_yaxes(title_text=label("viz.label.pc_y", scene.lang))
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.06,
        )
        scene.default_title = label("viz.label.pc_title", scene.lang, k=k)
        return fig


__all__ = ["parallel_coordinates"]
