"""``variation_scatter``: which variables vary enough within units for a fixed effect to use them.

One point per variable.  Across, the share of its variance that is left once each unit's mean is
removed (the *within* share); up, the share of the units that take two different values at some
point.  A variable at the bottom left is nearly absorbed by a unit effect; one at the top right has
plenty of within variation.  Grey points never change within a unit (constant or time-invariant:
a fixed effect absorbs them completely), and a variable that is the same for every unit in each
period is marked as common (a period effect absorbs it).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.variation_scatter import variation_scatter as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.vs_x": {
            "en": "Share of the variance left within units (%)",
            "fr": "Part de la variance qui reste au sein des unités (%)",
        },
        "viz.label.vs_y": {
            "en": "Share of the units that change (%)",
            "fr": "Part des unités qui changent (%)",
        },
        "viz.label.vs_varying": {
            "en": "varies within units",
            "fr": "varie au sein des unités",
        },
        "viz.label.vs_common": {
            "en": "same for all units in each period",
            "fr": "identique pour toutes les unités à chaque période",
        },
        "viz.label.vs_absorbed": {
            "en": "constant or time-invariant: a unit effect absorbs it",
            "fr": "constante ou fixe dans le temps : un effet d'unité l'absorbe",
        },
        "viz.label.vs_title": {
            "en": "{n} of {k} variables vary within units",
            "fr": "{n} variables sur {k} varient au sein des unités",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="axes",
    question={
        "en": "Which variables vary enough within the units for a fixed effect to identify them?",
        "fr": "Quelles variables varient assez au sein des unités pour qu'un effet fixe les "
        "identifie ?",
    },
    summary="Each variable by the share of its variance within units and the share of units that "
    "change.",
    wave=1,
    gallery=(
        GalleryExample(
            "variation_scatter",
            "Which variables a fixed effect can use: the within share and the units that change.",
            (),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("xtsum", "residual_variation"),
)

#: Texts of the points are written for this many variables; a longer list is still drawn.
_NAME_LIMIT = 60


@register_kind("variation_scatter", SPEC)
def variation_scatter(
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
    """Draw each variable by its within share of the variance and its share of changing units.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first 40 numeric variables of
        the panel (with a warning if there are more).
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
        ``False`` removes the key of the colours.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the points are drawn on.
    """
    with open_canvas(
        "variation_scatter",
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
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, 1.1 * theme_in_use.panel_height
            )
        colour_of = {
            "varying": canvas.colors[0],
            "common": canvas.colors[1 % len(canvas.colors)],
            "time_invariant": theme_in_use.grey,
            "constant": theme_in_use.grey,
        }
        x = 100.0 * np.nan_to_num(data.within_share, nan=0.0)
        y = 100.0 * np.nan_to_num(data.units_varying_share, nan=0.0)
        axes.scatter(
            x,
            y,
            s=46,
            c=[colour_of[kind] for kind in data.kinds],
            edgecolor=theme_in_use.background,
            linewidth=0.6,
            zorder=3,
        )
        if len(data.names) <= _NAME_LIMIT:
            for i, slot in _label_slots(x, y).items():
                axes.annotate(
                    data.names[i],
                    (x[i], y[i]),
                    xytext=(5, 4 if slot == 0 else -12),  # above the point, or below it
                    textcoords="offset points",
                    fontsize="small",
                    color=theme_in_use.muted,
                )
        axes.set_xlim(-4, 104)
        axes.set_ylim(-5, 108)
        axes.set_xlabel(label("viz.label.vs_x", canvas.lang))
        axes.set_ylabel(label("viz.label.vs_y", canvas.lang))
        groups = (  # (colour, the kinds that have it, the text of the key)
            ("varying", ("varying",), "viz.label.vs_varying"),
            ("common", ("common",), "viz.label.vs_common"),
            ("time_invariant", ("time_invariant", "constant"), "viz.label.vs_absorbed"),
        )
        shown = [
            (colour, key) for colour, kinds, key in groups if any(k in kinds for k in data.kinds)
        ]
        axes.legend(
            handles=[
                Patch(facecolor=colour_of[colour], label=label(key, canvas.lang))
                for colour, key in shown
            ],
            loc="upper center",
            bbox_to_anchor=(0.5, -0.2),
            ncol=len(shown),
            frameon=False,
            fontsize="small",
        )
        n_varying = sum(kind == "varying" for kind in data.kinds)
        canvas.default_title = label(
            "viz.label.vs_title", canvas.lang, n=n_varying, k=len(data.names)
        )
        return axes


def _label_slots(x: np.ndarray, y: np.ndarray) -> dict[int, int]:
    """Choose, for each point, whether its name goes above (0) or below (1) it.

    Going from left to right, a point whose name could run into the name of a point already
    placed (close on both axes, in percent) takes the other side, so that neighbours do not write
    over each other.
    """
    placed: list[tuple[float, float, int]] = []
    slots: dict[int, int] = {}
    for i in np.argsort(x, kind="stable"):
        slot = 0
        for px, py, ps in placed:
            if abs(x[i] - px) < 14 and abs(y[i] - py) < 12 and ps == slot:
                slot = 1 - slot
        placed.append((float(x[i]), float(y[i]), slot))
        slots[int(i)] = slot
    return slots


__all__ = ["variation_scatter"]
