"""``caterpillar_units``: which units are above or below the others, with how much certainty.

The mean of each unit as a dot, with its 95 % interval as a bar, the units in order of their mean
(the highest at the top): a caterpillar plot.  Bars that overlap the dotted line, the mean of all
the units, belong to units that cannot be told from the average; bars far from it are units that
sit high or low for good.  The interval says how well each unit's mean is known from its own
periods; it supposes those periods to be independent, which a persistent variable is not, so read
it as a guide and not as a test.  Many units draw a reproducible sample of 100; name units in
``highlight``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.caterpillar_units import DEFAULT_SAMPLE, LEVEL
from pyxtviz.data.heterogeneity.caterpillar_units import caterpillar_units as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cu_overall": {
            "en": "mean of the units",
            "fr": "moyenne des unités",
        },
        "viz.label.cu_units": {"en": "Units", "fr": "Unités"},
        "viz.label.cu_title": {
            "en": "{name}: mean of each unit and its {level:.0f} % interval",
            "fr": "{name} : moyenne de chaque unité et son intervalle à {level:.0f} %",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "Which units are above or below the others, and how sure is that?",
        "fr": "Quelles unités sont au-dessus ou en dessous des autres, avec leur incertitude "
        "(classement des moyennes) ?",
    },
    summary="The mean of each unit with its interval, the units ranked by mean.",
    wave=1,
    gallery=(
        GalleryExample(
            "caterpillar_units",
            "The mean growth of 25 countries with its 95 % interval, ranked; two named in colour.",
            ("growth",),
            {"sample": 25, "highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("between",),
)

#: With more units than this, only the highlighted units are named at the side of the bars.
_NAMED_UP_TO = 40


@register_kind("caterpillar_units", SPEC)
def caterpillar_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    level: float = LEVEL,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the mean of each unit with its interval, the units ranked by mean.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` (highest
        and lowest mean) and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 100).
    seed
        Seed of the sample.
    highlight
        Labels of units to draw in colour, with their name (they are always drawn).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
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
        Accepted for uniformity; the dotted line is named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the means and intervals are drawn on.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or another option is invalid.
    """
    with open_canvas(
        "caterpillar_units",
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
            variable,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            level=level,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        k = data.order.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.3 + 0.2 * min(k, 60))
            )
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        colours = canvas.colors
        face = [
            colours[(1 + marked[int(code)]) % len(colours)] if int(code) in marked else colours[0]
            for code in data.order
        ]
        rows = np.arange(k)
        has_interval = np.isfinite(data.low)
        axes.hlines(
            rows[has_interval],
            data.low[has_interval],
            data.high[has_interval],
            colors=[c for c, ok in zip(face, has_interval, strict=True) if ok],
            linewidth=1.3,
            zorder=3,
        )
        axes.scatter(
            data.mean,
            rows,
            s=22,
            c=face,
            edgecolor=theme_in_use.background,
            linewidth=0.5,
            zorder=4,
        )
        axes.axvline(
            data.overall_mean, color=theme_in_use.ink, linewidth=0.8, linestyle=":", zorder=2
        )
        axes.set_ylim(k - 0.5, -1.3)  # the highest mean on top, a free row above for the note
        axes.text(
            data.overall_mean,
            -0.95,
            label("viz.label.cu_overall", canvas.lang),
            ha="center",
            va="center",
            fontsize="small",
            color=theme_in_use.muted,
        )
        if k <= _NAMED_UP_TO:
            axes.set_yticks(
                rows, [str(u) for u in data.labels], fontsize="x-small" if k > 24 else None
            )
        else:  # too many to name: only the highlighted ones
            named = [i for i, code in enumerate(data.order) if int(code) in marked]
            axes.set_yticks(named, [str(data.labels[i]) for i in named], fontsize="x-small")
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(data.variable)
        axes.set_ylabel(label("viz.label.cu_units", canvas.lang))
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            axes.set_title(note, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.cu_title", canvas.lang, name=data.variable, level=100 * data.level
        )
        return axes


__all__ = ["caterpillar_units"]
