"""``convergence``: do the units that start low grow faster (beta convergence).

Each unit is a point: its initial level (the logarithm of its first value in the window) on the
horizontal axis and its average growth over the window on the vertical one.  The line is the least
squares fit; when it slopes down, the units that start low grow faster (convergence), when it
slopes up they fall further behind (divergence).  The slope, its standard error and the share of
the growth that the initial level explains are written on the figure.  It describes the units; it is
not a growth regression with controls.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.convergence import convergence as compute
from pyxtviz.draw.points import draw_cloud, point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.conv_x": {
            "en": "Initial level of {name} (log)",
            "fr": "Niveau initial de {name} (log)",
        },
        "viz.label.conv_y": {
            "en": "Average growth per period",
            "fr": "Croissance moyenne par période",
        },
        "viz.label.conv_note": {
            "en": "slope {beta:.3g} (standard error {se:.2g}), R² {r2:.2f}; {n} of {total} units",
            "fr": "pente {beta:.3g} (erreur type {se:.2g}), R² {r2:.2f} ; {n} unités sur {total}",
        },
        "viz.label.conv_converge": {"en": "convergence", "fr": "convergence"},
        "viz.label.conv_diverge": {"en": "divergence", "fr": "divergence"},
        "viz.label.conv_title": {
            "en": "{name}: {verdict}?",
            "fr": "{name} : {verdict} ?",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "Do the units that start low grow faster (beta convergence)?",
        "fr": "Les unités initialement basses croissent-elles plus vite (convergence bêta) ?",
    },
    summary="Average growth of each unit against its initial level, with the line.",
    wave=3,
    gallery=(
        GalleryExample(
            "convergence",
            "Average yearly growth of output against its initial level, one point per country.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("convergence", SPEC)
def convergence(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the average growth of each unit against its initial level.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (positive values); when omitted, the first numeric variable
        that changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the points.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note gives the line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the points are drawn on.

    Raises
    ------
    VizError
        If the variable has values that are not positive, or fewer than 5 units can be drawn.
    """
    import matplotlib

    with open_canvas(
        "convergence",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        style = point_style(data.initial.size)
        draw_cloud(
            axes,
            data.initial,
            data.growth,
            style,
            color=canvas.colors[0],
            edge=theme_in_use.background if not style.rasterized else "none",
        )
        ends = np.array([np.min(data.initial), np.max(data.initial)])
        axes.plot(
            ends,
            data.intercept + data.beta * ends,
            color=theme_in_use.ink,
            linewidth=1.3 * base,
            zorder=4,
        )
        axes.axhline(0.0, color=theme_in_use.grid, linewidth=0.8, zorder=1)
        axes.set_xlabel(label("viz.label.conv_x", canvas.lang, name=data.variable))
        axes.set_ylabel(label("viz.label.conv_y", canvas.lang))
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.conv_note",
                canvas.lang,
                beta=data.beta,
                se=data.std_error,
                r2=data.r_squared,
                n=data.n_units,
                total=data.n_total,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.conv_title",
            canvas.lang,
            name=data.variable,
            verdict=label(
                "viz.label.conv_converge" if data.converges else "viz.label.conv_diverge",
                canvas.lang,
            ),
        )
        return axes


__all__ = ["convergence"]
