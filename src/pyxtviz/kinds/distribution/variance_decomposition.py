"""``variance_decomposition``: how much of each variable varies between units, how much within.

One bar per variable, 100 % wide, split into the *between* part (the units differ from each other)
and the *within* part (a unit changes over time).  The parts are the relative sizes of the
variances of Stata's ``xtsum``: ``s_w^2 / (s_b^2 + s_w^2)`` is the within share, the diagnostic that
``PanelData.xtsum`` of ``pyxtpanel`` adds.  A variable that is nearly all between has little for a
fixed effect to learn from; one that is nearly all within is not much changed by it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.variance_decomposition import (
    variance_decomposition as compute,
)
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.vd_between": {"en": "between units", "fr": "entre les unités"},
        "viz.label.vd_within": {"en": "within units", "fr": "au sein des unités"},
        "viz.label.vd_share": {
            "en": "Share of the variation (%)",
            "fr": "Part de la variation (%)",
        },
        "viz.label.vd_percent": {"en": "{pct:.0f} %", "fr": "{pct:.0f} %"},
        "viz.label.vd_title": {
            "en": "Where the variation comes from, {k} variable(s)",
            "fr": "D'où vient la variation, {k} variable(s)",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "How much of the variance is between the units, and how much within?",
        "fr": "Quelle part de la variance est entre les unités, quelle part au sein ?",
    },
    summary="For each variable, the share of the variation between units and within units.",
    wave=1,
    gallery=(
        GalleryExample(
            "variance_decomposition",
            "Between and within shares of the variation of four variables.",
            (["growth", "income", "trade", "wage"],),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("xtsum", "variation"),
    stata="xtsum",
)


@register_kind("variance_decomposition", SPEC)
def variance_decomposition(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw, for each variable, the between and within shares of its variation.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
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
        ``False`` removes the key of the two parts.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the bars are drawn on.
    """
    with open_canvas(
        "variance_decomposition",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variables, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        k = len(data.names)
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(0.55 * theme_in_use.panel_height, 1.5 + 0.38 * k)
            )
        between_colour, within_colour = (canvas.colors[i % len(canvas.colors)] for i in range(2))
        between = 100.0 * np.nan_to_num(data.between_share, nan=0.0)
        within = 100.0 * np.nan_to_num(data.within_share, nan=0.0)
        rows = np.arange(k)
        axes.barh(rows, between, height=0.62, color=between_colour, zorder=3)
        axes.barh(rows, within, height=0.62, left=between, color=within_colour, zorder=3)
        for i in range(k):  # the percentage in each part wide enough to hold it
            for start, width, colour in (
                (0.0, between[i], between_colour),
                (between[i], within[i], within_colour),
            ):
                if width >= 9.0:
                    axes.text(
                        start + width / 2,
                        i,
                        label("viz.label.vd_percent", canvas.lang, pct=width),
                        ha="center",
                        va="center",
                        fontsize="small",
                        color=_ink_on(colour),
                    )
        axes.set_yticks(rows, data.names)
        axes.invert_yaxis()
        axes.set_xlim(0, 100)
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(label("viz.label.vd_share", canvas.lang))
        axes.legend(
            handles=[
                Patch(facecolor=between_colour, label=label("viz.label.vd_between", canvas.lang)),
                Patch(facecolor=within_colour, label=label("viz.label.vd_within", canvas.lang)),
            ],
            loc="upper center",
            bbox_to_anchor=(0.5, -0.22 if k > 1 else -0.4),
            ncol=2,
            frameon=False,
            fontsize="small",
        )
        canvas.default_title = label("viz.label.vd_title", canvas.lang, k=k)
        return axes


def _ink_on(colour: str) -> str:
    """Return white or black, whichever reads better on ``colour``."""
    from matplotlib.colors import to_rgb

    red, green, blue = to_rgb(colour)
    return "#ffffff" if 0.299 * red + 0.587 * green + 0.114 * blue < 0.6 else "#111111"


__all__ = ["variance_decomposition"]
