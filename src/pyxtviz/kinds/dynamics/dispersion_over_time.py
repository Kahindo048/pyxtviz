"""``dispersion_over_time``: does the spread between the units grow or shrink.

The dispersion of the variable across the units in each period, as a line (the standard deviation,
the coefficient of variation or, for sigma convergence, the standard deviation of the logarithm),
with the least-squares line through it dashed.  A falling line is convergence, the units becoming
more alike; a rising one is divergence.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.dispersion_over_time import dispersion_over_time as compute
from pyxtviz.draw.time_axis import format_time_axis, time_axis_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.dot_sd": {"en": "Standard deviation", "fr": "Écart-type"},
        "viz.label.dot_cv": {"en": "Coefficient of variation", "fr": "Coefficient de variation"},
        "viz.label.dot_log_sd": {
            "en": "Standard deviation of the log",
            "fr": "Écart-type du logarithme",
        },
        "viz.label.dot_note": {
            "en": "dashed: trend {slope:+.3g} per period; {change:+.0%} from the first to the last "
            "period",
            "fr": "tirets : tendance {slope:+.3g} par période ; {change:+.0%} de la première à la "
            "dernière période",
        },
        "viz.label.dot_title": {
            "en": "Dispersion of {name} between units",
            "fr": "Dispersion de {name} entre les unités",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "Does the dispersion between units rise or fall (sigma convergence)?",
        "fr": "La dispersion entre les unités augmente-t-elle ou diminue-t-elle (convergence "
        "sigma) ?",
    },
    summary="The spread of the variable across the units in each period, with its trend.",
    wave=2,
    gallery=(
        GalleryExample(
            "dispersion_over_time",
            "The standard deviation of the log of output across countries, year by year.",
            ("output",),
            {"measure": "log_sd"},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("dispersion_over_time", SPEC)
def dispersion_over_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    measure: Literal["sd", "cv", "log_sd"] = "sd",
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the dispersion of a variable across the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    measure
        ``"sd"`` (standard deviation, default), ``"cv"`` (coefficient of variation, a positive
        mean needed) or ``"log_sd"`` (standard deviation of the logarithm, positive values
        needed).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the line.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note names the dashed line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dispersion is drawn on.

    Raises
    ------
    VizError
        If ``measure`` is unknown, the variable is not positive where needed, or no period has
        enough units.
    """
    import matplotlib

    with open_canvas(
        "dispersion_over_time",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, measure=measure, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        colour = canvas.colors[0]
        if np.isfinite(data.slope):
            ends = np.array([data.positions[0], data.positions[-1]])
            axes.plot(
                time_axis_values(calendar, ends),
                data.intercept + data.slope * ends,
                color=theme_in_use.ink,
                linewidth=base,
                linestyle="--",
                zorder=3,
            )
        axes.plot(
            x,
            data.dispersion,
            color=colour,
            linewidth=1.5 * base,
            marker="o",
            markersize=4,
            zorder=4,
        )
        axes.set_ylim(bottom=0)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label(f"viz.label.dot_{data.measure}", canvas.lang))
        format_time_axis(axes, calendar)
        if np.isfinite(data.slope) and np.isfinite(data.change):
            axes.text(
                0.99,
                -0.2,
                label("viz.label.dot_note", canvas.lang, slope=data.slope, change=data.change),
                transform=axes.transAxes,
                ha="right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        canvas.default_title = label("viz.label.dot_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["dispersion_over_time"]
