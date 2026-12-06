"""``residual_vs_fitted``: the residuals against the fitted values, with a mean by group.

The residual of every row against its fitted value, with a line at 0, and over the cloud the mean
of the residuals in groups of fitted values of the same size (the dots, with 95 % bars) and the
band of one standard deviation of the residuals in each group.  Without structure the dots lie
around 0 and the band keeps one width; a curve in the dots is a missing non-linearity, a band that
widens with the fitted values is heteroskedasticity.  The note counts the dots whose bar misses 0
(a guide, not a test).  The fitted values and the residuals are columns of the panel.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.residual_vs_fitted import BINS
from pyxtviz.data.diagnostics.residual_vs_fitted import residual_vs_fitted as compute
from pyxtviz.draw.points import draw_cloud, point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.rvf_x": {"en": "Fitted values of {name}", "fr": "Valeurs ajustées de {name}"},
        "viz.label.rvf_y": {"en": "Residuals ({name})", "fr": "Résidus ({name})"},
        "viz.label.rvf_note": {
            "en": "{bins} groups of {size} rows; {off} of them have a mean away from 0 "
            "(95 % bar); band: one standard deviation",
            "fr": "{bins} groupes de {size} lignes ; {off} ont une moyenne loin de 0 (barre à "
            "95 %) ; bande : un écart type",
        },
        "viz.label.rvf_title": {
            "en": "Residuals against fitted values",
            "fr": "Résidus contre valeurs ajustées",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Do the residuals have a structure against the fitted values?",
        "fr": "Les résidus ont-ils une structure (résidus contre valeurs ajustées, lissage "
        "binné) ?",
    },
    summary="The residuals against the fitted values, with their mean and spread by group.",
    wave=3,
    gallery=(
        GalleryExample(
            "residual_vs_fitted",
            "The residuals against the fitted values, with the mean (dots, 95 % bars) and the "
            "spread (band) of each group of fitted values; here growth stands in for the residuals "
            "and income for the fitted values.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("residual_vs_fitted", SPEC)
def residual_vs_fitted(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    bins: int = BINS,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the residuals against the fitted values, with their mean and spread by group.

    Parameters
    ----------
    panel
        The declared panel.
    x
        The column of fitted values (added to the panel with ``with_frame``), on the horizontal
        axis.
    y
        The column of residuals, on the vertical axis.
    bins
        Groups of fitted values, from 2 to 200 (default 20).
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the cloud, the
        second the group means.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the note under the graph explains the dots and the band.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the cloud is drawn on.

    Raises
    ------
    VizError
        If ``bins`` is not a whole number from 2 to 200, or too few rows have both columns.
    """
    with open_canvas(
        "residual_vs_fitted",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, x, y, bins=bins, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.05
            )
        cloud, strong = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        style = point_style(data.x.size)
        draw_cloud(
            axes,
            data.x,
            data.y,
            style,
            color=cloud,
            edge=theme_in_use.background if not style.rasterized else "none",
        )
        known = np.isfinite(data.bin_sd)
        axes.fill_between(
            data.bin_x[known],
            (data.bin_mean - data.bin_sd)[known],
            (data.bin_mean + data.bin_sd)[known],
            color=strong,
            alpha=0.15,
            linewidth=0,
            zorder=2,
        )
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.9, zorder=4)
        bar = np.isfinite(data.bin_se)
        axes.vlines(
            data.bin_x[bar],
            (data.bin_mean - 1.96 * data.bin_se)[bar],
            (data.bin_mean + 1.96 * data.bin_se)[bar],
            color=strong,
            linewidth=1.2,
            zorder=5,
        )
        axes.plot(
            data.bin_x,
            data.bin_mean,
            "o",
            color=strong,
            markersize=5.5,
            markeredgecolor=theme_in_use.background,
            markeredgewidth=0.6,
            zorder=6,
        )
        axes.set_xlabel(label("viz.label.rvf_x", canvas.lang, name=data.x_name))
        axes.set_ylabel(label("viz.label.rvf_y", canvas.lang, name=data.y_name))
        wrap_to_axes(
            axes.annotate(
                label(
                    "viz.label.rvf_note",
                    canvas.lang,
                    bins=data.bin_n.size,
                    size=int(round(data.n_obs / data.bin_n.size)),
                    off=data.n_off,
                ),
                xy=(0.0, 0.0),
                xycoords="axes fraction",
                xytext=(0, -42),
                textcoords="offset points",
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            ),
            axes,
        )
        canvas.default_title = label("viz.label.rvf_title", canvas.lang)
        return axes


__all__ = ["residual_vs_fitted"]
