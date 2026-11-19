"""``bubble_periods``: how the cloud of ``x`` and ``y`` moves, with a size and a colour.

A few periods side by side on common axes (the earliest first).  Each unit is a bubble at its
``(x, y)``; the area of the bubble can follow a third variable (``size``) and its colour a fourth
(``color``), with the same scales in every panel so that bubbles can be compared from one period to
the next.  A period with more than 400 units is drawn at a reproducible sample of them.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.colors import Normalize
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.bubble_periods import MAX_PERIODS
from pyxtviz.data.relations.bubble_periods import bubble_periods as compute
from pyxtviz.draw.facets import grid_shape
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

#: Smallest and largest area of a bubble (points squared) when a size variable is given.
_AREA = (8.0, 120.0)

register_messages(
    "viz",
    {
        "viz.label.bp_panel": {"en": "{period} ({n} units)", "fr": "{period} ({n} unités)"},
        "viz.label.bp_size": {
            "en": "area: {name} ({low:.3g} to {high:.3g})",
            "fr": "surface : {name} ({low:.3g} à {high:.3g})",
        },
        "viz.label.bp_title": {
            "en": "{y} against {x} over the periods",
            "fr": "{y} selon {x} au fil des périodes",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "How does the cloud of x and y, with a size and a colour, change over time "
        "(small multiples)?",
        "fr": "Comment le nuage x-y, avec une taille et une couleur, évolue-t-il (petits "
        "multiples par période) ?",
    },
    summary="The cloud of x and y in a few periods, bubbles sized and coloured by two variables.",
    wave=3,
    gallery=(
        GalleryExample(
            "bubble_periods",
            "Growth against income in six years, the area of a bubble following wages and "
            "its colour the trade.",
            ("income", "growth"),
            {"size": "wage", "color": "trade"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("bubble_periods", SPEC)
def bubble_periods(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    size: str | None = None,
    color: str | None = None,
    n_periods: int = MAX_PERIODS,
    sample_seed: int = 0,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the cloud of ``x`` and ``y`` in a few periods, with a size and a colour.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the horizontal and vertical axes (required).
    size
        Optional variable whose value sets the area of each bubble.
    color
        Optional variable whose value sets the colour of each bubble (a continuous scale: the
        palette asked for, ``"viridis"`` by default).
    n_periods
        Periods drawn, from 2 to 6 (default 6), evenly spread.
    sample_seed
        Seed of the sample of units of a period that has more than 400.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the first colour of a categorical one
        is the bubbles when no colour variable is given.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar and the note are the key.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``n_periods`` is not from 2 to 6, or no period has enough
        units.
    """
    with open_canvas(
        "bubble_periods",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(
            panel,
            cast("str", x),
            cast("str", y),
            size=size,
            color=color,
            n_periods=n_periods,
            sample_seed=sample_seed,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use, calendar = canvas.theme, panel.calendar
        fig = cast("Figure", canvas.fig)
        m = data.positions.size
        rows, columns = grid_shape(m, max_columns=3)
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 2.0 * rows + 0.6)
            )
        axes = np.atleast_1d(
            fig.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)
        ).ravel()
        x0, x1, y0, y1 = data.limits
        pad_x, pad_y = 0.05 * (x1 - x0 or 1.0), 0.05 * (y1 - y0 or 1.0)
        norm = (
            Normalize(*data.color_range)
            if data.color_range is not None and data.color_range[1] > data.color_range[0]
            else None
        )
        image = None
        for i, ax in enumerate(axes[:m]):
            if data.size is not None and data.size_range is not None:
                low, high = data.size_range
                span = (high - low) or 1.0
                area: Any = _AREA[0] + (_AREA[1] - _AREA[0]) * (data.size[i] - low) / span
            else:
                area = 24.0
            if data.color is not None:
                image = ax.scatter(
                    data.x[i],
                    data.y[i],
                    s=area,
                    c=data.color[i],
                    cmap=canvas.cmap,
                    norm=norm,
                    alpha=0.75,
                    edgecolor=theme_in_use.background,
                    linewidth=0.3,
                    zorder=3,
                )
            else:
                ax.scatter(
                    data.x[i],
                    data.y[i],
                    s=area,
                    color=canvas.colors[0],
                    alpha=0.7,
                    edgecolor=theme_in_use.background,
                    linewidth=0.3,
                    zorder=3,
                )
            ax.set_xlim(x0 - pad_x, x1 + pad_x)
            ax.set_ylim(y0 - pad_y, y1 + pad_y)
            ax.set_title(
                label(
                    "viz.label.bp_panel",
                    canvas.lang,
                    period=calendar.labels(data.positions[i : i + 1])[0],
                    n=int(data.n_units[i]),
                ),
                fontsize="small",
            )
        for ax in axes[m:]:
            ax.set_axis_off()
        for ax in axes[:m]:
            ax.label_outer()
        for ax in axes[:m]:
            if ax.get_subplotspec().is_last_row():
                ax.set_xlabel(data.x_name)
            if ax.get_subplotspec().is_first_col():
                ax.set_ylabel(data.y_name)
        if image is not None:
            bar = fig.colorbar(image, ax=list(axes[:m]), shrink=0.8, pad=0.02, fraction=0.04)
            bar.set_label(data.color_name or "")
            bar.outline.set_visible(False)
        canvas.default_title = label(
            "viz.label.bp_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        if data.size_name is not None and data.size_range is not None:
            canvas.default_title += "\n" + label(
                "viz.label.bp_size",
                canvas.lang,
                name=data.size_name,
                low=data.size_range[0],
                high=data.size_range[1],
            )
        return fig


__all__ = ["bubble_periods"]
