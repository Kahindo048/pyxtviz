"""``entry_exit_cohorts``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.entry_exit_cohorts`: the computation is the same
(``pyxtviz.data.entry_exit_cohorts``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.structure.entry_exit_cohorts import entry_exit_cohorts as compute
from pyxtviz.interactive._canvas import (
    PIXELS_PER_INCH,
    open_scene,
)
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("entry_exit_cohorts")
def entry_exit_cohorts(
    panel: ExtendedPanelLike,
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
    """Draw the cohorts of entry and the entries and exits of each period.

    Parameters
    ----------
    panel
        The declared panel.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the colour map of the cohorts, and
        its first two colours for the entries and the exits.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the bars are named in the figure.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If the time window holds no observation.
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
        data = compute(panel, time=time, lang=scene.lang)
        calendar, theme = panel.calendar, scene.theme
        n_cohorts, n_periods = data.share.shape
        fig = scene.subplots(
            2,
            1,
            shared_xaxes=True,
            row_heights=[2.0, 1.0],
            vertical_spacing=0.06,
        )
        scene.height_for_rows(
            round(max(1.3 * theme.panel_height, 3.4 + 0.12 * n_cohorts) * PIXELS_PER_INCH), extra=0
        )
        periods = [str(p) for p in calendar.labels(data.positions)]
        cohorts = [
            label("viz.label.eec_cohort", scene.lang, period=name, n=int(data.size[row]))
            for row, name in enumerate(calendar.labels(data.cohorts))
        ]
        fig.add_heatmap(
            z=data.share,
            x=periods,
            y=cohorts,
            zmin=0,
            zmax=1,
            colorscale=scene.colorscale,
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<br>%{z:.1%}<extra></extra>",
            colorbar={
                "title": {
                    "text": label("viz.label.eec_bar", scene.lang),
                    "font": {"color": theme.muted},
                },
                "tickvals": [0, 0.5, 1],
                "ticktext": ["0", "50", "100"],
                "outlinewidth": 0,
                "thickness": 14,
                "len": 0.6,
            },
            row=1,
            col=1,
        )
        first, second = scene.colors[0], scene.colors[1 % len(scene.colors)]
        for values, key, colour in (
            (data.entries, "viz.label.eec_enter", first),
            (-data.exits, "viz.label.eec_leave", second),
        ):
            fig.add_bar(
                x=periods,
                y=values,
                marker={"color": colour},
                name=label(key, scene.lang),
                hovertemplate="%{x}<br>%{fullData.name}: %{y:d}<extra></extra>",
                showlegend=False,
                row=2,
                col=1,
            )
        fig.update_layout(barmode="relative", bargap=0.2)
        for key, y, colour, anchor in (
            ("viz.label.eec_enter", 0.95, first, "top"),
            ("viz.label.eec_leave", 0.05, second, "bottom"),
        ):
            fig.add_annotation(
                text=label(key, scene.lang),
                xref="x domain",
                yref="y domain",
                x=0.01,
                y=y,
                xanchor="left",
                yanchor=anchor,
                showarrow=False,
                font={"color": colour, "size": 12},
                row=2,
                col=1,
            )
        step = max(1, -(-n_cohorts // 12))
        fig.update_yaxes(
            type="category",
            autorange="reversed",
            showgrid=False,
            tickmode="array",
            tickvals=cohorts[::step],
            tickfont={"size": 9},
            title_text=label("viz.label.eec_y", scene.lang),
            row=1,
            col=1,
        )
        tick_step = max(1, -(-n_periods // 8))
        fig.update_xaxes(
            type="category",
            showgrid=False,
            tickmode="array",
            tickvals=periods[::tick_step],
        )
        fig.update_xaxes(title_text=panel.time_name, row=2, col=1)
        fig.update_yaxes(title_text=label("viz.label.eec_units", scene.lang), row=2, col=1)
        scene.note(
            label("viz.label.eec_note", scene.lang, initial=data.n_initial, n=data.n_units),
            y=-0.22,
        )
        scene.default_title = label("viz.label.eec_title", scene.lang)
        return fig


__all__ = ["entry_exit_cohorts"]
