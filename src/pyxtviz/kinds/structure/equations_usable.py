"""``equations_usable``: the equations a dynamic-panel estimator has left, period by period.

The grey area is the number of observations of the variable in each period; the two lines are the
equations that survive the transformation of a dynamic model with ``lags`` lags, in first
differences (solid) and in forward orthogonal deviations (dashed).  Holes in the panel cost more
equations in first differences than in orthogonal deviations: the gap between the two lines is the
price of the choice.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.equations_usable import equations_usable as compute
from pyxtviz.draw.labels import end_labels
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
        "viz.label.eq_observed": {"en": "observed", "fr": "observées"},
        "viz.label.eq_fd": {"en": "first differences", "fr": "différences premières"},
        "viz.label.eq_fod": {"en": "orthogonal deviations", "fr": "écarts orthogonaux"},
        "viz.label.eq_y": {"en": "Observations or equations", "fr": "Observations ou équations"},
        "viz.label.eq_note": {
            "en": "units with an equation: {fd} of {n} (differences), {fod} of {n} (deviations)",
            "fr": "unités avec une équation : {fd} sur {n} (différences), {fod} sur {n} (écarts)",
        },
        "viz.label.eq_title": {
            "en": "Equations usable for {name} with {lags} lag(s)",
            "fr": "Équations utilisables pour {name} avec {lags} retard(s)",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "How many equations are left to a dynamic estimator, by period, in first "
        "differences and in forward orthogonal deviations?",
        "fr": "Combien d'équations reste-t-il à un estimateur dynamique, par période, en "
        "différences premières et en FOD ?",
    },
    summary="Observations and usable equations by period, in differences and in deviations.",
    wave=2,
    gallery=(
        GalleryExample(
            "equations_usable",
            "Equations left to a model of growth with one lag, in each year.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("usable_equations",),
)


@register_kind("equations_usable", SPEC)
def equations_usable(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    exog: Sequence[str] = (),
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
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
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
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
    matplotlib.axes.Axes
        The axes the counts are drawn on.

    Raises
    ------
    VizError
        If ``lags`` is not a whole number from 0 to 10.
    """
    import matplotlib

    with open_canvas(
        "equations_usable",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, lags=lags, exog=exog, time=time, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = time_axis_values(calendar, data.positions)
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        axes.fill_between(x, 0, data.observed, color=theme_in_use.grey, alpha=0.35, zorder=1.5)
        axes.plot(x, data.fd, color=first, linewidth=1.2 * base, zorder=3)
        axes.plot(x, data.fod, color=second, linewidth=1.2 * base, linestyle="--", zorder=3)
        axes.set_ylim(bottom=0)
        end_labels(
            axes,
            x,
            [data.observed.astype(float), data.fd.astype(float), data.fod.astype(float)],
            [
                label("viz.label.eq_observed", canvas.lang),
                label("viz.label.eq_fd", canvas.lang),
                label("viz.label.eq_fod", canvas.lang),
            ],
            [theme_in_use.muted, first, second],
        )
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.eq_y", canvas.lang))
        format_time_axis(axes, calendar)
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.eq_note",
                canvas.lang,
                fd=data.n_units_fd,
                fod=data.n_units_fod,
                n=data.n_units,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.eq_title", canvas.lang, name=data.variable, lags=data.lags
        )
        return axes


__all__ = ["equations_usable"]
