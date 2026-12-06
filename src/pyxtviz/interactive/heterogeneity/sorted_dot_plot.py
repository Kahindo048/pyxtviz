"""``sorted_dot_plot``, interactive: the figure drawn with plotly, with hover and zoom.

The plotly version of :func:`pyxtviz.sorted_dot_plot`: the computation is the same
(``pyxtviz.data.sorted_dot_plot``).  The arguments are the same, with ``width`` and
``height`` in pixels instead of ``figsize`` and no ``ax``.  What the screen adds: the values
under the pointer, and zoom.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.heterogeneity.sorted_dot_plot import sorted_dot_plot as compute
from pyxtviz.interactive._canvas import PIXELS_PER_INCH, join_lines, open_scene
from pyxtviz.interactive._spec import register_interactive
from pyxtviz.kinds.heterogeneity.sorted_dot_plot import _NAMED_UP_TO
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("sorted_dot_plot")
def sorted_dot_plot(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: Sequence[Any] | None = None,
    sort: Literal["end", "start", "change"] = "end",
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
    """Draw each unit's value in two periods as a dumbbell.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    periods
        Two different values of the time variable to compare; default: the first and the last
        period of the window.
    sort
        ``"end"`` (default), ``"start"`` or ``"change"``: how the units are ordered.
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units to draw (default 30).
    seed
        Seed of the random draw.
    highlight
        Labels of units whose name is drawn in colour (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the first two colours are the bars
        that rose and fell.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the two colours.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.

    Raises
    ------
    VizError
        If ``sort`` is unknown, ``periods`` is not two different periods, or no unit has a value in
        both.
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
            periods=periods,
            sort=sort,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=scene.lang,
        )
        calendar, theme, fig = panel.calendar, scene.theme, scene.fig
        k = data.labels.size
        scene.height_for_rows(
            round(max(theme.panel_height, 1.3 + 0.2 * min(k, 80)) * PIXELS_PER_INCH), extra=0
        )
        rose, fell = scene.colors[0], scene.colors[1 % len(scene.colors)]
        rows = np.arange(k)
        names = [str(u) for u in data.labels]
        up = np.asarray(data.change >= 0)
        for mask, colour, key in (
            (up, rose, "viz.label.sdp_rose"),
            (~up, fell, "viz.label.sdp_fell"),
        ):
            xs, ys, _ = join_lines(
                ([data.start[i], data.end[i]], [rows[i], rows[i]], names[i])
                for i in np.flatnonzero(mask)
            )
            fig.add_scatter(
                x=xs,
                y=ys,
                mode="lines",
                line={"color": colour, "width": 3},
                name=label(key, scene.lang),
                hoverinfo="skip",
            )
        edge = [rose if flag else fell for flag in up]
        both = np.column_stack([data.start, data.end, data.change])
        fig.add_scatter(
            x=data.start,
            y=rows,
            mode="markers",
            marker={"color": theme.background, "size": 9, "line": {"color": edge, "width": 2}},
            text=names,
            customdata=both,
            hovertemplate=(
                "<b>%{text}</b><br>first %{customdata[0]:.4g}<br>last %{customdata[1]:.4g}"
                "<br>change %{customdata[2]:+.4g}<extra></extra>"
            ),
            showlegend=False,
        )
        fig.add_scatter(
            x=data.end,
            y=rows,
            mode="markers",
            marker={"color": edge, "size": 9},
            text=names,
            customdata=both,
            hovertemplate=(
                "<b>%{text}</b><br>first %{customdata[0]:.4g}<br>last %{customdata[1]:.4g}"
                "<br>change %{customdata[2]:+.4g}<extra></extra>"
            ),
            showlegend=False,
        )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        codes = data.codes.tolist()
        shown = (
            list(range(k)) if k <= _NAMED_UP_TO else [i for i, c in enumerate(codes) if c in marked]
        )
        ticks = []
        for i in shown:
            if codes[i] in marked:
                colour = scene.colors[(1 + marked[codes[i]]) % len(scene.colors)]
                ticks.append(f'<span style="color:{colour}"><b>{names[i]}</b></span>')
            else:
                ticks.append(names[i])
        fig.update_yaxes(
            range=[k - 0.5, -0.5], tickmode="array", tickvals=shown, ticktext=ticks, showgrid=False
        )
        fig.update_xaxes(title_text=data.variable)
        fig.update_layout(
            showlegend=True,
            legend={"x": 1, "xanchor": "right", "y": 0, "yanchor": "bottom"},
        )
        first_name, last_name = calendar.labels(data.positions)
        scene.note(
            label(
                "viz.label.sdp_note",
                scene.lang,
                first=first_name,
                last=last_name,
                n=data.n_both,
                total=data.n_units,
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
            "viz.label.sdp_title",
            scene.lang,
            name=data.variable,
            first=first_name,
            last=last_name,
        )
        return fig


__all__ = ["sorted_dot_plot"]
