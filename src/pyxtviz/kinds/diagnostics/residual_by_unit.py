"""``residual_by_unit``: the variance of the residuals compared between units.

One dot per unit at the standard deviation of its residuals, joined to the dashed line of the
overall standard deviation, the units in order of their spread (the largest at the top) unless
``sort="unit"``.  The title gives the modified Wald test for groupwise heteroskedasticity of
``pyxtpanel`` over *all* the units, not only the ones drawn.  The test needs long panels: with few
periods per unit it rejects too often, and the figure says so.  The residuals are a column of the
panel, and by default the mean of each unit is removed, as in a fixed-effects fit.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.residual_by_unit import DEFAULT_SAMPLE
from pyxtviz.data.diagnostics.residual_by_unit import residual_by_unit as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, p_text, sample_note, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: With this many units or fewer, each row is named at the side of the plot.
_NAMED_UP_TO = 60

register_messages(
    "viz",
    {
        "viz.label.rbu_units_sd": {
            "en": "Units, the largest spread first",
            "fr": "Unités, la plus grande dispersion d'abord",
        },
        "viz.label.rbu_units": {"en": "Units", "fr": "Unités"},
        "viz.label.rbu_xlabel": {
            "en": "Standard deviation of the residuals of the unit",
            "fr": "Écart type des résidus de l'unité",
        },
        "viz.label.rbu_overall": {
            "en": "all units {value:.3g}",
            "fr": "toutes les unités {value:.3g}",
        },
        "viz.label.rbu_short": {
            "en": "median {t:g} periods per unit: the test rejects too often when T is small",
            "fr": "médiane de {t:g} périodes par unité : le test rejette trop souvent quand T est "
            "petit",
        },
        "viz.label.rbu_left_out": {
            "en": "{n} units with fewer than 2 residuals left out",
            "fr": "{n} unités de moins de 2 résidus écartées",
        },
        "viz.label.rbu_title": {
            "en": "{name}: equal variance in all {g} units? chi2 = {stat:.1f} (p {p})",
            "fr": "{name} : même variance dans les {g} unités ? chi2 = {stat:.1f} (p {p})",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Does the variance of the residuals differ between units (groupwise "
        "heteroskedasticity)?",
        "fr": "La variance des résidus diffère-t-elle selon les unités (hétéroscédasticité "
        "groupée) ?",
    },
    summary="The standard deviation of the residuals of each unit, and the groupwise Wald test.",
    wave=2,
    gallery=(
        GalleryExample(
            "residual_by_unit",
            "The spread of each country's growth around its own mean, the widest first, against "
            "the overall spread (dashed), with the groupwise Wald test in the title.",
            ("growth",),
            {"highlight": ["C03"]},
        ),
    ),
    options=("variables", "units", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("wald_groupwise",),
)


@register_kind("residual_by_unit", SPEC)
def residual_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = True,
    sort: str = "sd",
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
    """Draw the spread of the residuals of each unit and test that it is the same.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals before the test (default), as in the
        residuals of a fixed-effects fit; ``False`` uses the column as it is.
    sort
        ``"sd"`` (default: the largest standard deviation first) or ``"unit"`` (the order of the
        panel).
    units
        Labels of the units to draw instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.  The test always uses every unit.
    sample
        Units drawn when more are tested (a random sample fixed by ``seed``; default 60).
    seed
        Seed of the sample.
    highlight
        Labels of units to name in colour.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the dots.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the dashed line is named on the figure.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dots are drawn on.

    Raises
    ------
    VizError
        If ``sort`` is invalid, fewer than two units have residuals, or the test is not defined.
    """
    with open_canvas(
        "residual_by_unit",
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
            within=within,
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
                theme_in_use.width, min(14.0, max(theme_in_use.panel_height, 1.6 + 0.13 * n))
            )
        rows = np.arange(n)
        colour = canvas.colors[0]
        axes.hlines(
            rows, data.overall_sd, data.sd, color=theme_in_use.grey, linewidth=0.9, zorder=2
        )
        axes.plot(data.sd, rows, "o", color=colour, markersize=5.5 if n <= 40 else 4.0, zorder=3)
        axes.axvline(
            data.overall_sd, color=theme_in_use.ink, linewidth=1.0, linestyle="--", zorder=4
        )
        axes.annotate(
            label("viz.label.rbu_overall", canvas.lang, value=data.overall_sd),
            xy=(data.overall_sd, 0.0),
            xycoords=("data", "axes fraction"),
            xytext=(4, 4),
            textcoords="offset points",
            ha="left",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        axes.set_ylim(n - 0.5, -0.5)
        axes.set_xlim(left=0)
        if n <= _NAMED_UP_TO:
            axes.set_yticks(
                rows, [str(u) for u in data.labels], fontsize="small" if n <= 25 else "x-small"
            )
            for i, row in enumerate(data.highlight.tolist()):
                tick = axes.get_yticklabels()[row]
                tick.set_color(canvas.colors[(1 + i) % len(canvas.colors)])
                tick.set_fontweight("bold")
        else:
            axes.set_yticks([])
        axes.grid(False, axis="y")
        axes.set_ylabel(
            label("viz.label.rbu_units_sd" if sort == "sd" else "viz.label.rbu_units", canvas.lang)
        )
        axes.set_xlabel(label("viz.label.rbu_xlabel", canvas.lang))
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
            ),
            label("viz.label.rbu_left_out", canvas.lang, n=data.n_left_out)
            if data.n_left_out
            else "",
            label("viz.label.rbu_short", canvas.lang, t=data.median_t) if data.is_short else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            wrap_to_axes(
                axes.annotate(
                    note,
                    xy=(0.0, 0.0),
                    xycoords="axes fraction",
                    xytext=(0, -50),
                    textcoords="offset points",
                    ha="left",
                    va="top",
                    fontsize="small",
                    color=theme_in_use.muted,
                ),
                axes,
            )
        canvas.default_title = label(
            "viz.label.rbu_title",
            canvas.lang,
            name=data.variable,
            g=data.n_tested,
            stat=data.statistic,
            p=p_text(data.pvalue),
        )
        return axes


__all__ = ["residual_by_unit"]
