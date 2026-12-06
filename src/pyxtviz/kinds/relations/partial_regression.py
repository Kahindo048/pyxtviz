"""``partial_regression``: the relation of ``y`` and ``x`` once other variables are held.

The added-variable plot: ``y`` and ``x`` are each stripped of what the controls (and, by default,
the unit effects) explain, and the leftovers are plotted against each other.  The slope of the
line is exactly the coefficient of ``x`` in the regression of ``y`` on ``x`` and the controls
(Frisch-Waugh-Lovell), so the picture shows whether that coefficient comes from the bulk of the
points or from a few.  The dotted line is the slope with nothing held, to see what the controls
change.  The standard error is the ordinary one of least squares: it treats the rows as
independent.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.partial_regression import partial_regression as compute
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
        "viz.label.pr_x": {"en": "{name} given {given}", "fr": "{name} sachant {given}"},
        "viz.label.pr_y": {"en": "{name} given {given}", "fr": "{name} sachant {given}"},
        "viz.label.pr_units": {"en": "the units", "fr": "les unités"},
        "viz.label.pr_nothing": {"en": "nothing", "fr": "rien"},
        "viz.label.pr_note": {
            "en": "slope {slope:.3g} (standard error {se:.2g}), without the controls {raw:.3g}; "
            "partial correlation {r:.2f}; {n} rows",
            "fr": "pente {slope:.3g} (erreur type {se:.2g}), sans les contrôles {raw:.3g} ; "
            "corrélation partielle {r:.2f} ; {n} lignes",
        },
        "viz.label.pr_title": {
            "en": "{y} on {x}, holding the controls",
            "fr": "{y} selon {x}, contrôles tenus constants",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "What is the relation of x and y after controlling for other variables "
        "(added-variable plot)?",
        "fr": "Quelle relation x-y après contrôle d'autres variables (graphique de régression "
        "partielle) ?",
    },
    summary="The residuals of y against the residuals of x, given controls and unit effects.",
    wave=3,
    gallery=(
        GalleryExample(
            "partial_regression",
            "Growth against income given wages and the country effects.",
            ("income", "growth"),
            {"controls": ["wage"]},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("within",),
)


@register_kind("partial_regression", SPEC)
def partial_regression(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    controls: Sequence[str] = (),
    unit_effects: bool = True,
    sample_seed: int = 0,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the residuals of ``y`` against the residuals of ``x`` given controls.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variable of interest and of the outcome (required).
    controls
        Names of the variables to hold constant (possibly none).
    unit_effects
        Also take out a constant per unit (default ``True``).
    sample_seed
        Seed of the sample of rows drawn when there are more than 20 000.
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
        Accepted for uniformity; the note names the lines.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the points are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, too few rows are complete, or the controls explain ``x``
        entirely.
    """
    import matplotlib

    with open_canvas(
        "partial_regression",
        level="axes",
        ax=ax,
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
            controls=controls,
            unit_effects=unit_effects,
            sample_seed=sample_seed,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        style = point_style(data.ex.size)
        draw_cloud(
            axes,
            data.ex,
            data.ey,
            style,
            color=canvas.colors[0],
            edge=theme_in_use.background if not style.rasterized else "none",
        )
        ends = np.array([np.min(data.ex), np.max(data.ex)])
        if np.isfinite(data.raw_slope):
            axes.plot(
                ends,
                data.raw_slope * ends,
                color=theme_in_use.muted,
                linewidth=base,
                linestyle=":",
                zorder=4,
            )
        axes.plot(ends, data.slope * ends, color=theme_in_use.ink, linewidth=1.4 * base, zorder=5)
        given = (
            [*data.controls, label("viz.label.pr_units", canvas.lang)]
            if data.unit_effects
            else list(data.controls)
        )
        given_text = ", ".join(given) or label("viz.label.pr_nothing", canvas.lang)
        axes.set_xlabel(label("viz.label.pr_x", canvas.lang, name=data.x_name, given=given_text))
        axes.set_ylabel(label("viz.label.pr_y", canvas.lang, name=data.y_name, given=given_text))
        axes.axhline(0.0, color=theme_in_use.grid, linewidth=0.8, zorder=1)
        axes.axvline(0.0, color=theme_in_use.grid, linewidth=0.8, zorder=1)
        axes.text(
            0.99,
            -0.2,
            label(
                "viz.label.pr_note",
                canvas.lang,
                slope=data.slope,
                se=data.std_error,
                raw=data.raw_slope,
                r=data.partial_r,
                n=data.n,
            ),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.pr_title", canvas.lang, y=data.y_name, x=data.x_name
        )
        return axes


__all__ = ["partial_regression"]
