"""``balance_pre_post``: the balance of the covariates between treated units and controls.

A balance plot: one row per covariate, with the standardised difference between the treated units
and the controls (units not yet treated on the same dates, or never treated) before the event (the
filled dot) and from the event on (the hollow one).  The grey band is the range below which the
difference is usually read as small.  A covariate far from the band before the event means the
groups differed already; a dot that moves after it means the covariate changed with the event, or
the units compared are no longer the same.  It is a description, not a test.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.balance_pre_post import DEFAULT_THRESHOLD, DEFAULT_WINDOW
from pyxtviz.data.events.balance_pre_post import balance_pre_post as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.bpp_xlabel": {
            "en": "Standardised difference, treated minus not yet treated",
            "fr": "Différence standardisée, traitées moins pas encore traitées",
        },
        "viz.label.bpp_before": {"en": "before", "fr": "avant"},
        "viz.label.bpp_after": {"en": "after", "fr": "après"},
        "viz.label.bpp_note": {
            "en": "band: below {threshold:g}; {n} of {k} covariates inside it before the event; "
            "{cohorts} cohorts",
            "fr": "bande : sous {threshold:g} ; {n} covariables sur {k} dedans avant l'événement ; "
            "{cohorts} cohortes",
        },
        "viz.label.bpp_title": {
            "en": "Balance of {k} covariates around the event",
            "fr": "Équilibre de {k} covariables autour de l'événement",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="axes",
    question={
        "en": "Are the covariates balanced between treated units and controls (balance plot)?",
        "fr": "Les covariables sont-elles équilibrées entre traités et témoins (graphique "
        "d'équilibre) ?",
    },
    summary="The standardised difference of each covariate between treated units and controls.",
    wave=3,
    gallery=(
        GalleryExample(
            "balance_pre_post",
            "How far growth, income, wage and trade of the reforming countries are from those of "
            "the countries not yet reformed, before and after the reform.",
            (["growth", "income", "wage", "trade"],),
            {"indicator": "reform"},
        ),
    ),
    options=("variables", "style"),
    relies_on=(),
)

#: With this many covariates or fewer, each row is named; above, the figure keeps the first ones.
_MAX_ROWS = 40


@register_kind("balance_pre_post", SPEC)
def balance_pre_post(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: int = DEFAULT_WINDOW,
    threshold: float = DEFAULT_THRESHOLD,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the standardised difference of covariates between treated units and controls.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Numeric columns or Stata-style terms (``"D.x"``); when omitted, the first numeric
        variables that change over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (a value of the time variable, constant
        within the unit, missing if never treated).  Give exactly one of ``indicator`` and
        ``event_period``.
    window
        Periods before the event, and from it, over which each unit is averaged (default 3).
    threshold
        Half-width of the grey band: the absolute difference under which a covariate is usually
        read as balanced (default 0.1, a convention, not a test).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the difference
        before the event, the second the difference after it.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the two dots are named above the first row.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dots are drawn on.

    Raises
    ------
    VizError
        If ``window`` or ``threshold`` is invalid, the event is not defined, or no cohort has
        both treated units and controls.
    """
    with open_canvas(
        "balance_pre_post",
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
            variables,
            indicator=indicator,
            event_period=event_period,
            window=window,
            threshold=threshold,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        k = len(data.names)
        shown = min(k, _MAX_ROWS)
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height * 0.8, 1.6 + 0.35 * shown)
            )
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        rows = np.arange(shown)
        pre, post = data.smd[0, :shown], data.smd[1, :shown]
        reach = np.nanmax(np.abs(np.concatenate([pre, post, [data.threshold]]))) * 1.15
        axes.axvspan(-data.threshold, data.threshold, color=theme_in_use.grid, alpha=0.8, zorder=0)
        axes.axvline(0.0, color=theme_in_use.muted, linewidth=0.8, zorder=1)
        both = np.isfinite(pre) & np.isfinite(post)
        axes.hlines(
            rows[both], pre[both], post[both], color=theme_in_use.grey, linewidth=1, zorder=2
        )
        axes.scatter(pre, rows, s=46, color=first, zorder=4)
        axes.scatter(
            post,
            rows,
            s=46,
            facecolor=theme_in_use.background,
            edgecolor=second,
            linewidth=1.6,
            zorder=4,
        )
        axes.set_yticks(rows, data.names[:shown])
        axes.set_ylim(shown - 0.5, -1.3)
        axes.set_xlim(-reach, reach)
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(label("viz.label.bpp_xlabel", canvas.lang))
        top = int(np.flatnonzero(both)[0]) if both.any() else None
        if top is not None:
            left_first = pre[top] <= post[top]
            for value, text, colour, left in (
                (pre[top], "viz.label.bpp_before", first, left_first),
                (post[top], "viz.label.bpp_after", second, not left_first),
            ):
                axes.annotate(
                    label(text, canvas.lang),
                    xy=(value, top),
                    xytext=(-4 if left else 4, -8),
                    textcoords="offset points",
                    ha="right" if left else "left",
                    va="bottom",
                    fontsize="small",
                    color=colour,
                )
        note = axes.text(
            0.0,
            -0.2 - 0.04 * min(shown, 6) / 6,
            label(
                "viz.label.bpp_note",
                canvas.lang,
                threshold=data.threshold,
                n=data.n_balanced_before,
                k=k,
                cohorts=data.n_cohorts,
            ),
            transform=axes.transAxes,
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        wrap_to_axes(note, axes)
        canvas.default_title = label("viz.label.bpp_title", canvas.lang, k=k)
        return axes


__all__ = ["balance_pre_post"]
