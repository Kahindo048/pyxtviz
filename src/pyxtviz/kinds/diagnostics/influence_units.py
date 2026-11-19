"""``influence_units``: does a statistic of the panel hang on a single unit.

A dot for each of the units whose removal moves the statistic the most (a leave-one-unit-out
jackknife): the value of the statistic *without* that unit, the line being its value on the whole
panel.  The units are sorted by that value and joined to the line, so that a unit that drags the
statistic far to one side stands out at the end.  A unit whose removal gives the statistic the
opposite sign is in the second colour.  This describes the dependence on single units; it is not a
test and the units are not corrected for how many were tried.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.influence_units import influence_units as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: Units drawn when the call does not say.
DEFAULT_TOP = 15

register_messages(
    "viz",
    {
        "viz.option.inf_top": {
            "en": "top must be a whole number of at least 1, got {top!r}.",
            "fr": "top doit être un entier d'au moins 1, reçu {top!r}.",
        },
        "viz.label.inf_mean": {"en": "Mean of {name}", "fr": "Moyenne de {name}"},
        "viz.label.inf_sd": {"en": "Standard deviation of {name}", "fr": "Écart type de {name}"},
        "viz.label.inf_corr": {
            "en": "Correlation of {x} and {y}",
            "fr": "Corrélation de {x} et {y}",
        },
        "viz.label.inf_slope": {"en": "Slope of {y} on {x}", "fr": "Pente de {y} sur {x}"},
        "viz.label.inf_within_slope": {
            "en": "Within slope of {y} on {x}",
            "fr": "Pente intra de {y} sur {x}",
        },
        "viz.label.inf_x": {"en": "Without the unit", "fr": "Sans l'unité"},
        "viz.label.inf_all": {"en": "all units: {full:.3g}", "fr": "toutes : {full:.3g}"},
        "viz.label.inf_title": {
            "en": "{statistic}: {low:.3g} to {high:.3g} when one unit is left out "
            "(all units: {full:.3g})",
            "fr": "{statistic} : de {low:.3g} à {high:.3g} quand une unité est retirée "
            "(toutes : {full:.3g})",
        },
        "viz.label.inf_note": {
            "en": "the largest shift: {unit} ({without:.3g}); {n} of {total} units change the sign",
            "fr": "le plus grand écart : {unit} ({without:.3g}) ; {n} unités sur {total} changent "
            "le signe",
        },
        "viz.label.inf_note_stable": {
            "en": "the largest shift: {unit} ({without:.3g}); no unit changes the sign",
            "fr": "le plus grand écart : {unit} ({without:.3g}) ; aucune unité ne change le signe",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Does a statistic of the panel hang on a single unit?",
        "fr": "Une statistique dépend-elle d'une seule unité (retrait d'une unité à la fois) ?",
    },
    summary="A statistic recomputed without each unit in turn: the units that move it the most.",
    wave=3,
    gallery=(
        GalleryExample(
            "influence_units",
            "The mean of growth recomputed without each country in turn: the 15 countries whose "
            "removal moves it the most.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "style"),
)


@register_kind("influence_units", SPEC)
def influence_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    x: str | None = None,
    y: str | None = None,
    statistic: str = "mean",
    top: int = DEFAULT_TOP,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw a statistic of the panel without each of the units that move it the most.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The variable of ``"mean"`` and ``"sd"``; when omitted, the first numeric variable that
        changes over time.
    x, y
        The two variables of ``"corr"``, ``"slope"`` (of ``y`` on ``x``) and ``"within_slope"``.
    statistic
        ``"mean"`` (default), ``"sd"``, ``"corr"``, ``"slope"`` or ``"within_slope"``.
    top
        Units drawn: those whose removal moves the statistic the most (default 15).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the
        units and the units that change the sign.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; there is no key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dots are drawn on.

    Raises
    ------
    VizError
        If ``statistic`` or ``top`` is invalid, the variables do not fit the statistic, or it
        cannot be computed without each unit.
    """
    import matplotlib

    with open_canvas(
        "influence_units",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        if isinstance(top, bool) or not isinstance(top, (int, np.integer)) or top < 1:
            key = "viz.option.inf_top"
            raise VizError(message(key, canvas.lang, top=top), key=key)
        data = compute(panel, variable, x=x, y=y, statistic=statistic, lang=canvas.lang)
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        shift = np.abs(data.shift)
        shift[np.isnan(shift)] = -1.0
        chosen = np.argsort(-shift, kind="stable")[: int(top)]
        chosen = chosen[np.argsort(data.without[chosen], kind="stable")]
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 0.28 * chosen.size + 1.6)
            )
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        rows = np.arange(chosen.size)
        values = data.without[chosen]
        flips = np.sign(values) * np.sign(data.full) < 0
        base = matplotlib.rcParams["lines.linewidth"]
        axes.axvline(data.full, color=theme_in_use.ink, linewidth=1.2 * base, zorder=2)
        axes.hlines(rows, data.full, values, color=theme_in_use.grid, linewidth=base, zorder=1)
        axes.scatter(
            values,
            rows,
            s=36,
            color=np.where(flips, second, first),
            edgecolors=theme_in_use.background,
            linewidths=0.6,
            zorder=3,
        )
        axes.set_yticks(rows)
        axes.set_yticklabels([str(unit) for unit in data.labels[chosen]], fontsize="small")
        axes.set_ylim(-0.7, chosen.size - 0.3)
        axes.margins(x=0.08)
        axes.set_xlabel(label("viz.label.inf_x", canvas.lang))
        axes.annotate(
            label("viz.label.inf_all", canvas.lang, full=data.full),
            xy=(data.full, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(4, -3),
            textcoords="offset points",
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        name = label(
            f"viz.label.inf_{data.statistic}",
            canvas.lang,
            name=data.names[0],
            x=data.names[0],
            y=data.names[-1],
        )
        valid = data.without[np.isfinite(data.without)]
        top_unit = data.most_influential
        fields = {
            "unit": data.labels[top_unit],
            "without": data.without[top_unit],
            "n": data.n_reversing,
            "total": data.n_units,
        }
        note = label(
            "viz.label.inf_note" if data.n_reversing else "viz.label.inf_note_stable",
            canvas.lang,
            **fields,
        )
        headline = label(
            "viz.label.inf_title",
            canvas.lang,
            statistic=name,
            low=float(np.min(valid)),
            high=float(np.max(valid)),
            full=data.full,
        )
        canvas.default_title = f"{headline}\n{note}"
        return axes


__all__ = ["influence_units"]
