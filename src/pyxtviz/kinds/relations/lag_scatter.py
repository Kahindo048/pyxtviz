"""``lag_scatter``: is a variable persistent, overall and within units.

Two panels that plot the value of a variable against its own value ``lag`` periods earlier
(``L1.x`` on the horizontal axis, as in Stata).  On the left the pairs as they are, with the
45-degree line of no change; on the right the same pairs after removing each unit's mean (the
within persistence, the correlation of ``PanelData.autocorr`` of ``pyxtpanel``).  A variable can be
very persistent overall only because units differ for good, and not at all within them.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.lag_scatter import MAX_LAG
from pyxtviz.data.relations.lag_scatter import lag_scatter as compute
from pyxtviz.draw.points import point_style
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ls_overall": {"en": "Overall", "fr": "Globale"},
        "viz.label.ls_within": {
            "en": "Within units (minus each unit's mean)",
            "fr": "Au sein des unités (moins la moyenne de chaque unité)",
        },
        "viz.label.ls_fit": {
            "en": "slope {slope:.2f}, correlation {rho:.2f}, {n} pairs",
            "fr": "pente {slope:.2f}, corrélation {rho:.2f}, {n} paires",
        },
        "viz.label.ls_title": {
            "en": "{name} against its value {lag} period(s) earlier",
            "fr": "{name} selon sa valeur {lag} période(s) plus tôt",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="figure",
    question={
        "en": "Is a variable persistent: its value against its own lag, overall and within units?",
        "fr": "Une variable est-elle persistante (x contre son retard), globalement et au sein des "
        "unités ?",
    },
    summary="A variable against its own lag, overall and within units, with the slopes.",
    wave=1,
    gallery=(
        GalleryExample(
            "lag_scatter",
            "Growth against its value one year earlier: overall, and within countries.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("lag", "within"),
)


@register_kind("lag_scatter", SPEC)
def lag_scatter(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lag: int = 1,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw a variable against its own lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term; when omitted, the first numeric variable that changes over
        time.
    lag
        The lag in calendar periods, from 1 to 50 (default 1).  A gap in the calendar removes the
        pair instead of pairing distant observations.
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; each panel writes its own slope and correlation.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``lag`` is not a whole number from 1 to 50, or no unit is observed in two periods
        ``lag`` apart.
    """
    with open_canvas(
        "lag_scatter",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, lag=lag, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.62 * theme_in_use.width)
        axes = fig.subplots(1, 2)
        style = point_style(data.n_pairs)
        for ax, kind, part, rho, colour in (
            (axes[0], "overall", data.overall, data.rho_overall, canvas.colors[0]),
            (
                axes[1],
                "within",
                data.within,
                data.rho_within,
                canvas.colors[1 % len(canvas.colors)],
            ),
        ):
            ax.scatter(
                part.x,
                part.y,
                s=style.size,
                color=colour,
                alpha=style.alpha,
                linewidth=0,
                rasterized=style.rasterized,
                zorder=3,
            )
            reach = np.array([np.min(part.x), np.max(part.x)])
            if kind == "overall":  # no change at all: the 45-degree line
                low, high = (
                    float(min(np.min(part.x), np.min(part.y))),
                    float(max(np.max(part.x), np.max(part.y))),
                )
                ax.plot([low, high], [low, high], color=theme_in_use.grey, linewidth=0.8, zorder=1)
            if np.isfinite(part.slope):
                ax.plot(
                    reach,
                    part.intercept + part.slope * reach,
                    color=theme_in_use.ink,
                    linewidth=1.1,
                    linestyle="--",
                    zorder=4,
                )
            ax.set_title(
                label(f"viz.label.ls_{kind}", canvas.lang),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            )
            ax.set_xlabel(f"L{data.lag}.{data.variable}")
            ax.text(
                0.03,
                0.97,
                label(
                    "viz.label.ls_fit",
                    canvas.lang,
                    slope=part.slope,
                    rho=rho,
                    n=data.n_pairs,
                ),
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        axes[0].set_ylabel(data.variable)
        canvas.default_title = label(
            "viz.label.ls_title", canvas.lang, name=data.variable, lag=data.lag
        )
        return fig


__all__ = ["MAX_LAG", "lag_scatter"]
