"""``unitroot_by_unit``: which units reject a unit root, one Dickey-Fuller test each.

One row per unit, in the order of its Dickey-Fuller t statistic (the most negative, the strongest
rejection, at the top): a filled dot where the unit rejects the unit root at the chosen level
(5 % by default), a hollow dot where it does not.  The title gives how many units reject and the
p-value of the Fisher panel test that combines them.  The statistics come from the test
``fisher`` of ``pyxtpanel``, run on the units drawn (a reproducible sample when there are many,
and the figure says so).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.unitroot_by_unit import DEFAULT_LAGS, DEFAULT_SAMPLE
from pyxtviz.data.diagnostics.unitroot_by_unit import unitroot_by_unit as compute
from pyxtviz.draw.annotate import corner_note, legend_below
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import comma_in, label, p_text, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.urbu_xlabel": {
            "en": "Dickey-Fuller t statistic (lags: {lags}, {deterministics})",
            "fr": "Statistique t de Dickey-Fuller (retards : {lags}, {deterministics})",
        },
        "viz.label.urbu_det_constant": {"en": "constant", "fr": "constante"},
        "viz.label.urbu_det_trend": {"en": "constant and trend", "fr": "constante et tendance"},
        "viz.label.urbu_det_drift": {"en": "drift", "fr": "dérive"},
        "viz.label.urbu_reject": {
            "en": "Rejects the unit root (p < {level})",
            "fr": "Rejette la racine unitaire (p < {level})",
        },
        "viz.label.urbu_keep": {"en": "Does not reject", "fr": "Ne rejette pas"},
        "viz.label.urbu_title": {
            "en": "{name}: unit root rejected at {pct} % for {k} / {n} units "
            "(combined test: p {p})",
            "fr": "{name} : racine unitaire rejetée à {pct} % pour {k} / {n} unités "
            "(test combiné : p {p})",
        },
        "viz.label.urbu_units": {"en": "Units", "fr": "Unités"},
        "viz.label.urbu_untested": {
            "en": "{n} units left out: series too short",
            "fr": "{n} unités écartées : séries trop courtes",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Which units reject the unit root (Dickey-Fuller statistic of each unit)?",
        "fr": "Quelles unités rejettent la racine unitaire (statistique de Dickey-Fuller par "
        "unité) ?",
    },
    summary="The Dickey-Fuller statistic of each unit, filled where the unit root is rejected.",
    wave=1,
    gallery=(
        GalleryExample(
            "unitroot_by_unit",
            "The Dickey-Fuller statistic of each country's growth, the strongest rejection at "
            "the top; filled dots reject a unit root at 5 %.",
            ("growth",),
            {"highlight": ["C03"]},
        ),
    ),
    options=("variables", "units", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("fisher", "details"),
)

#: With this many units or fewer, each row is named.
_NAMED_UP_TO = 60


def _number(value: float, lang: str) -> str:
    """Write a number with the decimal mark of the language."""
    text = f"{value:g}"
    return comma_in(text) if lang == "fr" else text


@register_kind("unitroot_by_unit", SPEC)
def unitroot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = DEFAULT_LAGS,
    deterministics: Literal["constant", "trend", "drift"] = "constant",
    level: float = 0.05,
    sort: Literal["statistic", "unit"] = "statistic",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the Dickey-Fuller statistic of each unit, and which units reject a unit root.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        Numeric column; when omitted, the first numeric variable that changes over time.
    lags
        Lagged differences in each unit's regression (default 1).
    deterministics
        ``"constant"`` (default), ``"trend"`` or ``"drift"``.
    level
        Level of the decision of each unit, strictly between 0 and 1 (default 0.05).
    sort
        ``"statistic"`` (default: the most negative statistic first) or ``"unit"`` (the order of
        the panel).
    units
        Labels of the units to test instead of all of them, or one of ``"top"``, ``"bottom"``
        and ``"most_varying"``.
    sample
        Units tested when the panel has more (a random sample fixed by ``seed``; default 100).
    seed
        Seed of the sample.
    highlight
        Labels of units whose names are written in colour on the axis.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour marks the units
        that reject.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        ``False`` to leave out the key of the two kinds of dot (default: shown).

    Returns
    -------
    matplotlib.axes.Axes
        The axes the statistics are drawn on.

    Raises
    ------
    VizError
        If ``sort`` or ``level`` is invalid, or ``panel`` is not a ``PanelData``.
    DataError
        If a series is too short or has gaps for the regression.
    """
    with open_canvas(
        "unitroot_by_unit",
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
            lags=lags,
            deterministics=deterministics,
            level=level,
            sort=sort,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        n = data.n_units
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, min(14.0, max(theme_in_use.panel_height, 1.6 + 0.2 * n))
            )
        rows = np.arange(n)
        strong = canvas.colors[0]
        rejects = data.rejects
        left = float(np.min(data.statistic)) - 0.5
        axes.hlines(rows, left, data.statistic, color=theme_in_use.grid, linewidth=0.7, zorder=1)
        size = 5.5 if n <= 40 else 4.0 if n <= 100 else 2.5
        axes.plot(
            data.statistic[rejects], rows[rejects], "o", color=strong, markersize=size, zorder=3
        )
        axes.plot(
            data.statistic[~rejects],
            rows[~rejects],
            "o",
            markerfacecolor=theme_in_use.background,
            markeredgecolor=theme_in_use.muted,
            markersize=size,
            zorder=3,
        )
        axes.set_ylim(n - 0.5, -0.5)
        axes.set_xlim(left=left)
        if n <= _NAMED_UP_TO:
            axes.set_yticks(
                rows,
                [str(unit) for unit in data.labels],
                fontsize="small" if n <= 25 else "x-small",
            )
            for i, row in enumerate(data.highlight.tolist()):
                tick = axes.get_yticklabels()[row]
                tick.set_color(canvas.colors[(1 + i) % len(canvas.colors)])
                tick.set_fontweight("bold")
        else:
            axes.set_yticks([])
        axes.grid(False, axis="y")
        axes.set_ylabel(label("viz.label.urbu_units", canvas.lang))
        axes.set_xlabel(
            label(
                "viz.label.urbu_xlabel",
                canvas.lang,
                lags=data.lags,
                deterministics=label(f"viz.label.urbu_det_{data.deterministics}", canvas.lang),
            )
        )
        if legend is not False:
            handles = [
                Patch(
                    facecolor=strong,
                    edgecolor="none",
                    label=label(
                        "viz.label.urbu_reject", canvas.lang, level=_number(data.level, canvas.lang)
                    ),
                ),
                Patch(
                    facecolor=theme_in_use.background,
                    edgecolor=theme_in_use.muted,
                    label=label("viz.label.urbu_keep", canvas.lang),
                ),
            ]
            legend_below(axes, handles)
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
            ),
            label("viz.label.urbu_untested", canvas.lang, n=data.n_untested)
            if data.n_untested
            else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            corner_note(axes, note, color=theme_in_use.muted)
        canvas.default_title = label(
            "viz.label.urbu_title",
            canvas.lang,
            name=data.variable,
            k=data.n_reject,
            n=n,
            pct=f"{100 * data.level:g}",
            p=p_text(data.combined_pvalue),
        )
        return axes


__all__ = ["unitroot_by_unit"]
