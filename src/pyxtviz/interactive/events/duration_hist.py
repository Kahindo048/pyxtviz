"""``duration_hist``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.duration_hist`: the computation is the same
(``pyxtviz.data.duration_hist``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.events.duration_hist import duration_hist as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, open_scene, with_opacity
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("duration_hist")
def duration_hist(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """Draw the lengths of the spells of a state and their survival.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete column (at most 50 distinct values), typically a regime or a 0/1 indicator;
        when omitted, the first numeric variable that changes over time.
    state
        The value whose spells are counted (default: the largest value of the variable).
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the spells.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lighter bars are explained in the title of the left graph.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the variable is not discrete or ``state`` is not one of its values.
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
        data = compute(panel, variable, state=state, lang=scene.lang)
        theme = scene.theme
        n_cut = int(data.cut.sum())
        fig = scene.subplots(
            1,
            2,
            horizontal_spacing=0.1,
            subplot_titles=[
                label("viz.label.dh_left", scene.lang, n=data.n_spells, cut=n_cut),
                label("viz.label.dh_right", scene.lang, n=data.n_spells - data.n_cut_start),
            ],
        )
        scene.height_for_rows(round(0.52 * theme.width * PIXELS_PER_INCH), extra=0)
        colour = scene.colors[0]
        centre = data.bin_start + (data.bin_width - 1) / 2
        bar = 0.9 * data.bin_width
        fig.add_bar(
            x=centre,
            y=data.complete,
            width=bar,
            marker={"color": colour},
            name=label("viz.label.dh_xlabel_left", scene.lang),
            hovertemplate="%{x:.0f}: %{y} spells ended<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.add_bar(
            x=centre,
            y=data.cut,
            width=bar,
            marker={"color": with_opacity(colour, 0.4)},
            hovertemplate="%{x:.0f}: %{y} spells cut<extra></extra>",
            showlegend=False,
            row=1,
            col=1,
        )
        fig.update_layout(barmode="stack")
        fig.update_xaxes(title_text=label("viz.label.dh_xlabel_left", scene.lang), row=1, col=1)
        fig.update_yaxes(title_text=label("viz.label.dh_ylabel_left", scene.lang), row=1, col=1)
        t = np.concatenate([[0], data.times]).astype(float)
        s = np.concatenate([[1.0], data.survival])
        fig.add_scatter(
            x=t,
            y=s,
            mode="lines",
            line={"color": colour, "width": 2.4, "shape": "hv"},
            fill="tozeroy",
            fillcolor=with_opacity(colour, 0.2),
            hovertemplate="duration %{x:.0f}<br>still going %{y:.1%}<extra></extra>",
            showlegend=False,
            row=1,
            col=2,
        )
        scene.hline(0.5, theme.muted, row=1, col=2)
        fig.update_yaxes(
            range=[0, 1.05],
            tickvals=[0, 0.25, 0.5, 0.75, 1.0],
            tickformat=".0%",
            title_text=label("viz.label.dh_ylabel_right", scene.lang),
            row=1,
            col=2,
        )
        fig.update_xaxes(title_text=label("viz.label.dh_xlabel_right", scene.lang), row=1, col=2)
        if np.isfinite(data.median):
            scene.vline(float(data.median), theme.muted, dash="dot", row=1, col=2)
            note = label("viz.label.dh_median", scene.lang, median=data.median)
        else:
            note = label("viz.label.dh_no_median", scene.lang)
        scene.corner_note(note, row=1, col=2)
        scene.default_title = label(
            "viz.label.dh_title", scene.lang, name=data.variable, state=f"{data.state:g}"
        )
        return fig


__all__ = ["duration_hist"]
