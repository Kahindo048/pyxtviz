"""``level_shifts``: where a unit jumps, and which units dominate the variation.

On the left, the units that weigh most in the within variation of the variable (their share of the
total within sum of squares), the *influential* ones, whose share is several times the average, in
the second colour; the dotted line is the average share.  On the right, the units whose level jumps
(the largest score exceeds the threshold): the dot is the size of the shift, the text the first
period after it.  The score compares the median of ``window`` periods before and after each date
with the spread of the unit.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.level_shifts import level_shifts as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ls_share": {
            "en": "Share of the within variation (%)",
            "fr": "Part de la variation intra-unité (%)",
        },
        "viz.label.ls_average": {"en": "average", "fr": "moyenne"},
        "viz.label.ls_left": {
            "en": "Units that weigh most ({n} influential)",
            "fr": "Unités qui pèsent le plus ({n} influentes)",
        },
        "viz.label.ls_right": {
            "en": "Level shifts ({n} units)",
            "fr": "Sauts de niveau ({n} unités)",
        },
        "viz.label.ls_shift": {"en": "Change of level", "fr": "Changement de niveau"},
        "viz.label.ls_none": {
            "en": "No unit has a level shift beyond {threshold:g}",
            "fr": "Aucune unité n'a un saut de niveau au-delà de {threshold:g}",
        },
        "viz.label.lsh_title": {
            "en": "{name}: level shifts and weight of the units",
            "fr": "{name} : sauts de niveau et poids des unités",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="figure",
    question={
        "en": "Where does the level of a unit jump, and which units dominate the variation "
        "across periods?",
        "fr": "Où la médiane d'une unité saute-t-elle, et quelles unités dominent la variation "
        "au sein ?",
    },
    summary="The units that weigh most in the within variation, and the units whose level jumps.",
    wave=3,
    gallery=(
        GalleryExample(
            "level_shifts",
            "The countries that weigh most in the variation of growth and those whose level jumps.",
            ("growth",),
            {"threshold": 1.2},
        ),
    ),
    options=("variables", "style"),
    relies_on=("level_shifts",),
)


@register_kind("level_shifts", SPEC)
def level_shifts(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    window: int = 3,
    threshold: float = 5.0,
    influence: float = 3.0,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the weight of the units in the within variation and their level shifts.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column; when omitted, the first numeric variable that changes over time.
    window
        Periods before and after a date that are compared (default 3).
    threshold
        Absolute score above which a unit is flagged (default 5).
    influence
        A unit is influential when its share of the within variation is at least this many times
        the average share (default 3).
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the units
        and the influential units.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the panels are named above them.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``window`` is below 2, ``threshold`` or ``influence`` is not positive, or no unit can
        be scored.
    """
    with open_canvas(
        "level_shifts",
        level="figure",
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
            window=window,
            threshold=threshold,
            influence=influence,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        k = data.share.size
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.5 + 0.22 * max(k, 4))
            )
        left, right = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.2, 1.0], "wspace": 0.45})
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        rows = np.arange(k)
        left.barh(
            rows,
            100 * data.share,
            height=0.7,
            color=[second if flag else first for flag in data.influential],
            zorder=3,
        )
        left.axvline(
            100.0 / data.n_scored, color=theme_in_use.ink, linewidth=0.9, linestyle=":", zorder=4
        )
        left.set_yticks(rows, [str(u) for u in data.share_labels], fontsize="small")
        left.set_ylim(k - 0.5, -0.5)
        left.grid(axis="y", visible=False)
        left.set_xlabel(label("viz.label.ls_share", canvas.lang))
        left.set_title(
            label("viz.label.ls_left", canvas.lang, n=data.n_influential),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        m = data.shift.size
        if m == 0:
            right.set_axis_off()
            right.text(
                0.5,
                0.5,
                label("viz.label.ls_none", canvas.lang, threshold=data.threshold),
                ha="center",
                va="center",
                transform=right.transAxes,
                color=theme_in_use.muted,
                wrap=True,
            )
        else:
            order = np.arange(m)
            right.axvline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
            right.hlines(order, 0.0, data.shift, color=first, linewidth=1.3, zorder=3)
            right.scatter(
                data.shift, order, s=30, color=first, edgecolor=theme_in_use.background, zorder=4
            )
            labels = panel.calendar.labels(data.shift_period)  # a period written as the user does
            for row, (value, period) in enumerate(zip(data.shift, labels, strict=True)):
                right.annotate(
                    str(period),
                    (value, row),
                    xytext=(6 if value >= 0 else -6, 0),
                    textcoords="offset points",
                    ha="left" if value >= 0 else "right",
                    va="center",
                    fontsize="x-small",
                    color=theme_in_use.muted,
                )
            right.set_yticks(order, [str(u) for u in data.shift_labels], fontsize="small")
            right.set_ylim(m - 0.5, -0.5)
            right.margins(x=0.2)
            right.grid(axis="y", visible=False)
            right.set_xlabel(label("viz.label.ls_shift", canvas.lang))
            right.set_title(
                label("viz.label.ls_right", canvas.lang, n=data.n_flagged),
                loc="left",
                fontsize="small",
                color=theme_in_use.muted,
            )
        canvas.default_title = label("viz.label.lsh_title", canvas.lang, name=data.variable)
        return fig


__all__ = ["level_shifts"]
