"""``cross_corr``: at which lag does ``x`` anticipate ``y``.

For each lag, two bars: the correlation of ``x`` with ``y`` that many periods later (to the right of
zero; earlier to the left), taken over all the rows (overall) and over what is left once each unit's
mean is removed (within).  The grey band is the band of a null correlation: bars that stay inside
it are indistinguishable from nothing.  A tall bar at a positive lag says that high ``x`` comes
before high ``y``.  Overall correlations are often high at every lag because units differ for good;
the within bars show what happens inside units.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.cross_corr import cross_corr as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cc_x": {
            "en": "Lag k: {x} in t against {y} in t + k",
            "fr": "Décalage k : {x} en t et {y} en t + k",
        },
        "viz.label.cc_y": {"en": "Correlation", "fr": "Corrélation"},
        "viz.label.cc_overall": {"en": "overall", "fr": "globale"},
        "viz.label.cc_within": {"en": "within units", "fr": "au sein des unités"},
        "viz.label.cc_note": {
            "en": "grey band: limits of a correlation of 0 (±1.96 / sqrt(n))",
            "fr": "bande grise : limites d'une corrélation nulle (±1,96 / sqrt(n))",
        },
        "viz.label.cc_title": {
            "en": "Cross-correlation of {x} and {y}",
            "fr": "Corrélation croisée de {x} et {y}",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "At which lag does x anticipate y (cross-correlation, overall and within)?",
        "fr": "À quel retard x anticipe-t-il y (corrélation croisée, globale et within) ?",
    },
    summary="The correlation of x with y at each lag, overall and within units.",
    wave=3,
    gallery=(
        GalleryExample(
            "cross_corr",
            "Income and growth: the correlation at each lag from -4 to 4 years.",
            ("income", "growth"),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("lag", "within"),
)


@register_kind("cross_corr", SPEC)
def cross_corr(
    panel: ExtendedPanelLike,
    x: str | None = None,
    y: str | None = None,
    *,
    max_lag: int = 4,
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the correlation of ``x`` with ``y`` at each lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (required).
    max_lag
        Largest lag, from 1 to 20 (default 4); the lags run from ``-max_lag`` to ``max_lag``.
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
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the overall
        and the within bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` removes the key of the two kinds of bars.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the bars are drawn on.

    Raises
    ------
    VizError
        If ``x`` or ``y`` is not given, ``max_lag`` is not from 1 to 20, or no pair can be formed.
    """
    with open_canvas(
        "cross_corr",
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
            panel, cast("str", x), cast("str", y), max_lag=max_lag, time=time, lang=canvas.lang
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        lags = data.lags.astype(float)
        axes.fill_between(
            lags,
            -data.band,
            data.band,
            step="mid",
            color=theme_in_use.grey,
            alpha=0.35,
            linewidth=0,
            zorder=1.5,
        )
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
        axes.bar(lags - 0.2, np.nan_to_num(data.overall), width=0.38, color=first, zorder=3)
        axes.bar(lags + 0.2, np.nan_to_num(data.within), width=0.38, color=second, zorder=3)
        axes.set_xticks(lags)
        axes.set_ylim(-1.05, 1.05)
        axes.set_xlabel(label("viz.label.cc_x", canvas.lang, x=data.x_name, y=data.y_name))
        axes.set_ylabel(label("viz.label.cc_y", canvas.lang))
        axes.legend(
            handles=[
                Patch(facecolor=first, label=label("viz.label.cc_overall", canvas.lang)),
                Patch(facecolor=second, label=label("viz.label.cc_within", canvas.lang)),
            ],
            frameon=False,
            loc="upper right",
        )
        axes.text(
            0.99,
            -0.2,
            label("viz.label.cc_note", canvas.lang),
            transform=axes.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.cc_title", canvas.lang, x=data.x_name, y=data.y_name
        )
        return axes


__all__ = ["cross_corr"]
