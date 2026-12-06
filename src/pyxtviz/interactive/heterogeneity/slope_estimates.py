"""``slope_estimates``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.slope_estimates`: the computation is the same
(``pyxtviz.data.slope_estimates``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.slope_estimates import slope_estimates as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.heterogeneity.slope_estimates import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("slope_estimates")
def slope_estimates(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    level: float = 0.95,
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
    """Draw the slope of ``y`` on ``x`` of each unit with its interval.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 40).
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
        Name of a palette, a list of colours or a ``Palette``; the first two colours are the units
        that agree with the common slope and the ones that do not.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note explains the colours.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``level`` is not strictly between 0 and 1, or fewer than 3
        units have a slope.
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
            cast("str", x),
            cast("str", y),
            level=level,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        theme, fig = scene.theme, scene.fig
        k = data.labels.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.4 + 0.2 * min(k, 80)) * PIXELS_PER_INCH), extra=0
        )
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        rows = np.arange(k)
        names = [str(u) for u in data.labels.tolist()]
        scene.vline(float(data.common), theme.ink, width=1.5)
        for flag, colour in ((False, first), (True, second)):
            at = np.flatnonzero(np.asarray(data.differs, dtype=bool) == flag)
            if at.size == 0:
                continue
            fig.add_scatter(
                x=data.slope[at],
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
                    "array": data.high[at] - data.slope[at],
                    "arrayminus": data.slope[at] - data.low[at],
                    "color": colour,
                    "thickness": 1.5,
                    "width": 0,
                },
                text=[names[i] for i in at],
                customdata=np.column_stack([data.low[at], data.high[at]]),
                hovertemplate=(
                    "<b>%{text}</b><br>slope %{x:.4g}"
                    "<br>[%{customdata[0]:.4g}, %{customdata[1]:.4g}]<extra></extra>"
                ),
                showlegend=False,
            )
        bold = {int(code) for code in data.selection.highlight.tolist()}
        codes = data.codes.tolist()
        shown = (
            list(range(k)) if k <= _NAMED_UP_TO else [i for i, c in enumerate(codes) if c in bold]
        )
        fig.update_yaxes(
            range=[k - 0.5, -0.5],
            tickmode="array",
            tickvals=shown,
            ticktext=[f"<b>{names[i]}</b>" if codes[i] in bold else names[i] for i in shown],
            showgrid=False,
        )
        fig.update_xaxes(
            title_text=label("viz.label.sest_x", scene.lang, y=data.y_name, x=data.x_name)
        )
        scene.note(
            label(
                "viz.label.sest_note",
                scene.lang,
                common=data.common,
                level=100 * data.level,
                n=data.n_differ,
                total=data.n_estimated,
            ),
            y=-0.2,
        )
        scene.note(
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, scene.lang
            ),
            y=1.06,
        )
        scene.default_title = label(
            "viz.label.sest_title", scene.lang, y=data.y_name, x=data.x_name
        )
        return fig


__all__ = ["slope_estimates"]
