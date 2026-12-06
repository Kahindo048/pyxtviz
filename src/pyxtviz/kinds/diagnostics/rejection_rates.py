"""``rejection_rates``: how often a panel test rejects, on panels shaped like yours.

For each strength of the alternative, the share of simulated panels on which the test rejects its
null at the chosen level: the left end of a curve is the size (it should sit on the dashed line of
the level, inside the grey band that the Monte Carlo error allows) and the rest is the power.  The
panels are simulated with the number of periods, the holes and (up to ``max_units``) the units of
the panel it is called on, and the tests are those of ``pyxtpanel``.  A test that cannot run on this
shape of panel is left out of the picture and named in the note.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.rejection_rates import DEFAULT_MAX_UNITS, DEFAULT_REPLICATIONS
from pyxtviz.data.diagnostics.rejection_rates import rejection_rates as compute
from pyxtviz.draw.labels import end_labels
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.rr_x_unit_root": {
            "en": "Distance of the root from 1 (0 = random walk)",
            "fr": "Écart de la racine à 1 (0 = marche aléatoire)",
        },
        "viz.label.rr_x_dependence": {
            "en": "Loading of the common factor (0 = independent units)",
            "fr": "Poids du facteur commun (0 = unités indépendantes)",
        },
        "viz.label.rr_y": {"en": "Rejection rate", "fr": "Taux de rejet"},
        "viz.label.rr_level": {"en": "level {level:.0f} %", "fr": "niveau {level:.0f} %"},
        "viz.label.rr_title": {
            "en": "Rejection rate at the {level:.0f} % level, {reps} simulated panels of {units} "
            "units x {periods} periods",
            "fr": "Taux de rejet au niveau {level:.0f} %, {reps} panels simulés de {units} "
            "unités x {periods} périodes",
        },
        "viz.label.rr_size": {
            "en": "no effect: {tests}",
            "fr": "sans effet : {tests}",
        },
        "viz.label.rr_size_item": {
            "en": "{test} {size:.0f} %{flag}",
            "fr": "{test} {size:.0f} %{flag}",
        },
        "viz.label.rr_above": {"en": " (above the band)", "fr": " (au-dessus de la bande)"},
        "viz.label.rr_below": {"en": " (below the band)", "fr": " (sous la bande)"},
        "viz.label.rr_note": {
            "en": "{units} of {total} units simulated{skipped}",
            "fr": "{units} unités sur {total} simulées{skipped}",
        },
        "viz.label.rr_skipped": {
            "en": "; not run on this shape: {names}",
            "fr": " ; non lancés sur cette forme : {names}",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "What are the size and the power of a test on a panel like this one?",
        "fr": "Quelles sont la taille et la puissance d'un test sur un panel comme celui-ci ?",
    },
    summary="Rejection rate of a panel test over simulated panels with the shape of this one.",
    wave=3,
    gallery=(
        GalleryExample(
            "rejection_rates",
            "The Pesaran CD test of cross-sectional dependence on panels simulated with the "
            "countries, the periods and the holes of the example: its size at no effect and its "
            "power as a common factor grows.",
            (),
            {"replications": 50},
        ),
    ),
    options=("style",),
    relies_on=("run_test",),
)


@register_kind("rejection_rates", SPEC)
def rejection_rates(
    panel: ExtendedPanelLike,
    *,
    tests: Sequence[str] = ("pesaran_cd",),
    strengths: Sequence[float] | None = None,
    replications: int = DEFAULT_REPLICATIONS,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sim_seed: int = 0,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the size and the power of panel tests simulated on the shape of a panel.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``); only its units and periods are used, not
        its values.
    tests
        Names of the tests, all of one kind: unit roots (``fisher``, ``im_pesaran_shin``,
        ``levin_lin_chu``, ``breitung``, ``harris_tzavalis``, ``cips``) or cross-sectional
        dependence (``pesaran_cd``, ``lm_cross_section``, ``friedman``, ``frees``).  Default
        ``("pesaran_cd",)``.
    strengths
        Strengths of the alternative, increasing, the first being 0 (the null): ``1 - rho`` for
        unit roots, the loading of a common factor for dependence.  Default: five values.
    replications
        Panels simulated for each strength, at least 10 (default 100).
    level
        Level of the decision, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Simulate this many units, a reproducible sample, when the panel has more (default 40).
    sim_seed
        Seed of the simulation and of that sample.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; one colour per test.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the curves are named at their end.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the curves are drawn on.

    Raises
    ------
    VizError
        If an option is invalid, ``panel`` is not a ``PanelData``, or no test can run on its shape.
    """
    import matplotlib

    with open_canvas(
        "rejection_rates",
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
            tests=tests,
            strengths=strengths,
            replications=replications,
            level=level,
            lags=lags,
            max_units=max_units,
            sim_seed=sim_seed,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = data.strengths
        percent = 100 * data.level
        axes.axhspan(
            data.level - data.band,
            data.level + data.band,
            color=theme_in_use.grid,
            alpha=0.6,
            linewidth=0,
            zorder=1,
        )
        axes.axhline(data.level, color=theme_in_use.ink, linewidth=1.0, linestyle="--", zorder=2)
        axes.annotate(
            label("viz.label.rr_level", canvas.lang, level=percent),
            xy=(1.0, data.level),
            xycoords=("axes fraction", "data"),
            xytext=(-3, 3),
            textcoords="offset points",
            ha="right",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        shown = np.flatnonzero(data.ran)
        colours = [canvas.colors[k % len(canvas.colors)] for k in range(len(shown))]
        for colour, i in zip(colours, shown, strict=True):
            rate, error = data.rates[i], 1.96 * data.errors[i]
            axes.fill_between(x, rate - error, rate + error, color=colour, alpha=0.18, linewidth=0)
            axes.plot(x, rate, color=colour, linewidth=1.5 * base, marker="o", markersize=4)
        axes.set_ylim(-0.02, 1.04)
        axes.margins(x=0.2)
        axes.set_xlabel(label(f"viz.label.rr_x_{data.scenario}", canvas.lang))
        axes.set_ylabel(label("viz.label.rr_y", canvas.lang))
        end_labels(axes, x, [data.rates[i] for i in shown], [data.tests[i] for i in shown], colours)
        skipped = [data.tests[i] for i in range(len(data.tests)) if not data.ran[i]]
        axes.text(
            0.01,
            0.97,
            label(
                "viz.label.rr_note",
                canvas.lang,
                units=data.n_units,
                total=data.n_units_total,
                skipped=label("viz.label.rr_skipped", canvas.lang, names=", ".join(skipped))
                if skipped
                else "",
            ),
            transform=axes.transAxes,
            ha="left",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        items = []
        for i in shown:
            size = float(data.size[i])
            flag = ""
            if np.isfinite(size) and abs(size - data.level) > data.band:
                flag = label(
                    "viz.label.rr_above" if size > data.level else "viz.label.rr_below",
                    canvas.lang,
                )
            items.append(
                label(
                    "viz.label.rr_size_item",
                    canvas.lang,
                    test=data.tests[i],
                    size=100 * size,
                    flag=flag,
                )
            )
        headline = label(
            "viz.label.rr_title",
            canvas.lang,
            level=percent,
            reps=data.replications,
            units=data.n_units,
            periods=data.n_periods,
        )
        canvas.default_title = (
            f"{headline}\n{label('viz.label.rr_size', canvas.lang, tests='; '.join(items))}"
        )
        return axes


__all__ = ["rejection_rates"]
