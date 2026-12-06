"""``equations_usable``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.equations_usable`: the computation is the same
(``pyxtviz.data.equations_usable``).  The arguments are the same, with ``width`` and ``height``
in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values under
the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.equations_usable import equations_usable as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import (
    HOVER,
    open_scene,
    with_opacity,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("equations_usable")
def equations_usable(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    exog: Sequence[str] = (),
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the observations and the usable equations of each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The dependent variable (a column); when omitted, the first numeric variable that changes
        over time.
    lags
        Lags of the variable among the regressors (0 for a static model); default 1.
    exog
        Other regressors that must exist after the transformation.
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
        Accepted for uniformity; the lines are named at their end.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``lags`` is not a whole number from 0 to 10.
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
        data = compute(panel, variable, lags=lags, exog=exog, time=time, lang=scene.lang)
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        x = time_values(calendar, data.positions)
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        names = [
            label("viz.label.eq_observed", scene.lang),
            label("viz.label.eq_fd", scene.lang),
            label("viz.label.eq_fod", scene.lang),
        ]
        for values, name, colour, dash, fill in (
            (data.observed, names[0], theme.grey, "solid", True),
            (data.fd, names[1], first, "solid", False),
            (data.fod, names[2], second, "dash", False),
        ):
            fig.add_scatter(
                x=x,
                y=values,
                mode="lines",
                name=name,
                line={"color": colour, "width": 0.5 if fill else 2.2, "dash": dash},
                fill="tozeroy" if fill else None,
                fillcolor=with_opacity(theme.grey, 0.35) if fill else None,
                hovertemplate=HOVER,
                showlegend=False,
            )
        scene.end_labels(
            x,
            [data.observed.astype(float), data.fd.astype(float), data.fod.astype(float)],
            names,
            [theme.muted, first, second],
        )
        fig.update_xaxes(title_text=panel.time_name)
        fig.update_yaxes(rangemode="tozero", title_text=label("viz.label.eq_y", scene.lang))
        scene.note(
            label(
                "viz.label.eq_note",
                scene.lang,
                fd=data.n_units_fd,
                fod=data.n_units_fod,
                n=data.n_units,
            )
        )
        scene.default_title = label(
            "viz.label.eq_title", scene.lang, name=data.variable, lags=data.lags
        )
        return fig


__all__ = ["equations_usable"]
