"""``duration_hist``: how long the spells of a state last, and how many survive.

On the left, the number of spells (runs of consecutive periods with the same value) of the chosen
state by length: the complete ones in colour, and on top of them, lighter, the ones cut at an end of
the observation of their unit, whose length is only a lower bound.  On the right, the share of the
spells still going after a number of periods (Kaplan-Meier: a spell cut at the end is censored, and
a spell cut at the start is left out), with the median length where the curve crosses one half.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator, PercentFormatter
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.events.duration_hist import duration_hist as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.dh_xlabel_left": {
            "en": "Length of the spell (periods)",
            "fr": "Durée (périodes)",
        },
        "viz.label.dh_ylabel_left": {"en": "Spells", "fr": "Épisodes"},
        "viz.label.dh_left": {
            "en": "{n} spells, {cut} cut at an end (lighter)",
            "fr": "{n} épisodes, {cut} tronqués à une extrémité (clairs)",
        },
        "viz.label.dh_xlabel_right": {
            "en": "Periods since the start",
            "fr": "Périodes depuis le début",
        },
        "viz.label.dh_ylabel_right": {
            "en": "Spells still going",
            "fr": "Épisodes encore en cours",
        },
        "viz.label.dh_right": {
            "en": "survival of {n} spells",
            "fr": "survie de {n} épisodes",
        },
        "viz.label.dh_median": {
            "en": "median length: {median:g}",
            "fr": "durée médiane : {median:g}",
        },
        "viz.label.dh_no_median": {
            "en": "median not reached",
            "fr": "médiane non atteinte",
        },
        "viz.label.dh_title": {
            "en": "How long the spells of {name} = {state} last",
            "fr": "Durée des épisodes où {name} = {state}",
        },
    },
)

SPEC = VizSpec(
    family="events",
    level="figure",
    question={
        "en": "How long do the spells last, and how many survive?",
        "fr": "Quelle est la durée des épisodes, et leur survie ?",
    },
    summary="The spells of a state by length, and the share of them still going after t periods.",
    wave=3,
    gallery=(
        GalleryExample(
            "duration_hist",
            "How long the countries stay in the highest regime, and the share of those stays "
            "that last at least a number of years.",
            ("regime",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("spells",),
)


@register_kind("duration_hist", SPEC)
def duration_hist(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the lengths of the spells of a state and their survival.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete column (at most 50 distinct values), typically a regime or a 0/1 indicator;
        when omitted, the first numeric variable that changes over time.
    state
        The value whose spells are counted (default: the largest value of the variable).
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the spells.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lighter bars are explained in the title of the left graph.

    Returns
    -------
    matplotlib.figure.Figure
        The figure with its two graphs.

    Raises
    ------
    VizError
        If the variable is not discrete or ``state`` is not one of its values.
    """
    with open_canvas(
        "duration_hist",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, state=state, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.52 * theme_in_use.width)
        left, right = fig.subplots(1, 2, gridspec_kw={"wspace": 0.3})
        colour = canvas.colors[0]
        centre = data.bin_start + (data.bin_width - 1) / 2
        bar = 0.9 * data.bin_width
        left.bar(centre, data.complete, width=bar, color=colour, zorder=3)
        left.bar(
            centre, data.cut, width=bar, bottom=data.complete, color=colour, alpha=0.4, zorder=3
        )
        left.xaxis.set_major_locator(MaxNLocator(integer=True))
        left.yaxis.set_major_locator(MaxNLocator(integer=True))
        left.set_xlabel(label("viz.label.dh_xlabel_left", canvas.lang))
        left.set_ylabel(label("viz.label.dh_ylabel_left", canvas.lang))
        n_cut = int(data.cut.sum())
        left.set_title(
            label("viz.label.dh_left", canvas.lang, n=data.n_spells, cut=n_cut),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        t = np.concatenate([[0], data.times]).astype(float)
        s = np.concatenate([[1.0], data.survival])
        right.fill_between(t, s, step="post", color=colour, alpha=0.2, linewidth=0)
        right.step(t, s, where="post", color=colour, linewidth=1.6, zorder=3)
        right.axhline(0.5, color=theme_in_use.muted, linewidth=0.8, linestyle=":", zorder=2)
        right.set_ylim(0, 1.05)
        right.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        right.yaxis.set_major_formatter(PercentFormatter(1.0))
        right.xaxis.set_major_locator(MaxNLocator(integer=True))
        right.set_xlabel(label("viz.label.dh_xlabel_right", canvas.lang))
        right.set_ylabel(label("viz.label.dh_ylabel_right", canvas.lang))
        right.set_title(
            label(
                "viz.label.dh_right",
                canvas.lang,
                n=data.n_spells - data.n_cut_start,
            ),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        if np.isfinite(data.median):
            right.axvline(data.median, color=theme_in_use.muted, linewidth=0.8, linestyle=":")
            note = label("viz.label.dh_median", canvas.lang, median=data.median)
        else:
            note = label("viz.label.dh_no_median", canvas.lang)
        right.annotate(
            note,
            xy=(0.97, 0.95),
            xycoords="axes fraction",
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.dh_title", canvas.lang, name=data.variable, state=f"{data.state:g}"
        )
        return fig


__all__ = ["duration_hist"]
