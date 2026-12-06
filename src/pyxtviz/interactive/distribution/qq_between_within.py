"""``qq_between_within``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.qq_between_within`: the computation is the same
(``pyxtviz.data.qq_between_within``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.distributions.qq_between_within import qq_between_within as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._qq import draw_qq
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("qq_between_within")
def qq_between_within(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the quantile-quantile plots of the unit means and of the within deviations.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the points.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the two plots are named above them.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If fewer than 8 unit means (or 8 deviations) are available, or a sample is constant.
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
        data = compute(panel, variable, time=time, lang=scene.lang)
        scene.height_for_rows(round(0.68 * scene.theme.width * PIXELS_PER_INCH), extra=0)
        draw_qq(
            scene,
            data.panels,
            titles=[label(f"viz.label.qqbw_{part.kind}", scene.lang) for part in data.panels],
            x_label=label("viz.label.qqbw_x", scene.lang),
            y_label=label("viz.label.qqbw_y", scene.lang),
        )
        scene.default_title = label("viz.label.qqbw_title", scene.lang, name=data.variable)
        return scene.fig


__all__ = ["qq_between_within"]
