"""``lorenz_periods``: how unequal the units are, in a few periods.

The Lorenz curve of the variable across the units, one curve per period (the earliest in the first
colour of the palette, the others following): the share of the total held by the poorest share of
the units.  The diagonal is perfect equality; the more a curve sags below it, the more unequal the
units.  The Gini coefficient of each period is named at the end of its curve; curves that move
toward the diagonal are a fall in inequality.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.dynamics.lorenz_periods import lorenz_periods as compute
from pyxtviz.draw.groups import group_colors
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.lor_x": {
            "en": "Share of the units, from the smallest",
            "fr": "Part des unités, de la plus petite",
        },
        "viz.label.lor_y": {"en": "Share of the total", "fr": "Part du total"},
        "viz.label.lor_curve": {
            "en": "{period}: Gini {gini:.2f}",
            "fr": "{period} : Gini {gini:.2f}",
        },
        "viz.label.lor_note": {
            "en": "diagonal: perfect equality; {shown} of {n} periods drawn",
            "fr": "diagonale : égalité parfaite ; {shown} périodes sur {n} dessinées",
        },
        "viz.label.lor_title": {
            "en": "Inequality of {name} between units",
            "fr": "Inégalité de {name} entre les unités",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "Does inequality between the units change (Lorenz curves by period)?",
        "fr": "L'inégalité entre les unités change-t-elle (courbes de Lorenz par période) ?",
    },
    summary="The Lorenz curve of the variable across the units in a few periods, with the Gini.",
    wave=3,
    gallery=(
        GalleryExample(
            "lorenz_periods",
            "The Lorenz curve of output across countries in five years, with the Gini of each.",
            ("output",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("lorenz_periods", SPEC)
def lorenz_periods(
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
    """Draw the Lorenz curve of a variable across the units in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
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
        Name of a palette, a list of colours or a ``Palette``; one colour per period, in order.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the curves are named at their end.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the curves are drawn on.

    Raises
    ------
    VizError
        If the variable has negative values, or no period has enough units.
    """
    import matplotlib

    with open_canvas(
        "lorenz_periods",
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
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.15
            )
        base = matplotlib.rcParams["lines.linewidth"]
        m = data.positions.size
        colours = group_colors(
            m, canvas.colors, pooled=theme_in_use.grey, missing=theme_in_use.muted
        ).colors
        axes.plot([0, 1], [0, 1], color=theme_in_use.ink, linewidth=0.9, linestyle=":", zorder=2)
        for i in range(m):
            axes.plot(
                data.population[i], data.share[i], color=colours[i], linewidth=1.3 * base, zorder=3
            )
        axes.set_xlim(0, 1)
        axes.set_ylim(0, 1)
        axes.set_box_aspect(1.0)
        axes.set_xlabel(label("viz.label.lor_x", canvas.lang))
        axes.set_ylabel(label("viz.label.lor_y", canvas.lang))
        periods = calendar.labels(data.positions)
        # the names go on the right of the square, where the curves end (all at 1)
        for i in range(m):
            axes.annotate(
                label(
                    "viz.label.lor_curve", canvas.lang, period=periods[i], gini=float(data.gini[i])
                ),
                (1.0, 0.0),
                xycoords="axes fraction",
                xytext=(8, 14 * (m - 1 - i) + 4),
                textcoords="offset points",
                fontsize="small",
                color=colours[i],
                va="bottom",
            )
        axes.text(
            0.5,
            -0.22,
            label("viz.label.lor_note", canvas.lang, shown=m, n=data.n_periods),
            transform=axes.transAxes,
            ha="center",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label("viz.label.lor_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["lorenz_periods"]
