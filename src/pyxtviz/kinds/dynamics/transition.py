"""``transition``: how units move from one state to the next between consecutive observations.

Moved from ``pyxtpanel`` (its ``plot(kind="transition")``): same name, same arguments, same look
under the theme ``paper``.  One panel, so the figure is of level ``"axes"``: it returns the
``Axes`` and draws on yours when you give ``ax=``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

from pyxtpanel.extend import Lang, register_messages

from pyxtviz.data.dynamics.transition import transition as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.trans_from": {"en": "Value at the earlier observation", "fr": "Valeur avant"},
        "viz.label.trans_to": {"en": "Value at the next observation", "fr": "Valeur suivante"},
        "viz.label.trans_note": {
            "en": "{n} transitions, % of each row",
            "fr": "{n} transitions, % de chaque ligne",
        },
        "viz.label.trans_dropped": {
            "en": "{n} spanning a calendar gap left out",
            "fr": "{n} enjambant un trou du calendrier écartées",
        },
        "viz.label.trans_bridged": {
            "en": "{n} bridge a calendar gap",
            "fr": "{n} enjambent un trou du calendrier",
        },
    },
)

SPEC = VizSpec(
    family="dynamics",
    level="axes",
    question={
        "en": "How do units move from one state to the next between consecutive periods?",
        "fr": "Comment les unités passent-elles d'un état à l'autre d'une période à la suivante ?",
    },
    summary="Heat map of the transition matrix between consecutive observations.",
    wave=0,
    gallery=(
        GalleryExample(
            "transition",
            "How countries move between three growth regimes from one observation to the next.",
            ("regime",),
            {},
        ),
        GalleryExample(
            "transition_fr",
            "The same matrix in French (decimal comma), leaving out the pairs across a gap.",
            ("regime",),
            {"gaps": "strict", "lang": "fr"},
        ),
    ),
    options=("variables", "style"),
    relies_on=("xttrans",),
    stata="xttrans",
)


@register_kind("transition", SPEC)
def transition(
    panel: Any,
    variable: str,
    *,
    gaps: Literal["bridge", "strict"] = "bridge",
    bins: int | Sequence[float] | None = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the row percentages of ``xttrans`` as a heat map with the value in each cell.

    The options are those of ``PanelData.xttrans``; the number of transitions that bridge a
    calendar gap is written on the figure when there are some.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A discrete variable, or a continuous one cut with ``bins``.
    gaps
        ``"bridge"`` (default, Stata): pair each observation with the unit's next row, whatever the
        calendar gap.  ``"strict"``: only pairs of consecutive periods.
    bins
        Discretize a continuous variable first (an addition of the package, not in Stata): an
        integer ``k`` cuts it at its ``k``-quantiles, a list gives the cut points.  Values are
        replaced by the number of the class, ``0`` for the lowest.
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
        ``None`` for the figure's own title (the number of transitions), a text, or ``""``.
    legend
        Accepted for uniformity; the heat map has a colour bar instead.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the heat map is drawn on.
    """
    from matplotlib.colors import LinearSegmentedColormap

    with open_canvas(
        "transition",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, gaps=gaps, bins=bins, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        matrix = data.percent
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width,
                max(0.94 * theme_in_use.panel_height, 0.45 * matrix.shape[0] + 1.4),
            )
        image = axes.imshow(
            matrix,
            cmap=LinearSegmentedColormap.from_list(
                "pyxtviz", [theme_in_use.background, canvas.colors[0]]
            ),
            vmin=0,
            vmax=100,
            aspect="auto",
        )
        axes.grid(False)
        axes.set_xticks(range(matrix.shape[1]), [f"{v:g}" for v in data.to_values])
        axes.set_yticks(range(matrix.shape[0]), [f"{v:g}" for v in data.from_values])
        axes.set_xlabel(label("viz.label.trans_to", canvas.lang))
        axes.set_ylabel(label("viz.label.trans_from", canvas.lang))
        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                axes.text(
                    j,
                    i,
                    f"{matrix[i, j]:.1f}",
                    ha="center",
                    va="center",
                    fontsize="small",
                    color=theme_in_use.background if matrix[i, j] > 55 else theme_in_use.ink,
                )
        note = label("viz.label.trans_note", canvas.lang, n=data.n_trans)
        if data.n_bridged:
            key = "viz.label.trans_dropped" if data.gaps == "strict" else "viz.label.trans_bridged"
            note += "; " + label(key, canvas.lang, n=data.n_bridged)
        axes.set_title(note, fontsize="small", color=theme_in_use.muted, loc="left")
        canvas.fig.colorbar(image, ax=axes, shrink=0.8, pad=0.02, label="%")
        return axes


__all__ = ["transition"]
