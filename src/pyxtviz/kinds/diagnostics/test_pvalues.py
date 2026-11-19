"""``test_pvalues``: what several tests say about one variable, side by side.

One row per test, with the p-value as a dot on a logarithmic scale and the null hypothesis written
under it.  The dot is filled where the test rejects its null at the chosen level (the shaded part
to the left of the dashed line) and hollow where it does not.  The nulls differ, and so does the
meaning of a rejection: for a unit-root test it is stationarity, for the Hadri test a unit root,
for a test of cross-sectional dependence dependence; read each null.  A test that cannot run on
the panel, often for want of a strongly balanced panel, is listed with the reason.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from pyxtpanel.extend import Lang, register_messages

from pyxtviz.data.diagnostics.test_pvalues import DEFAULT_MAX_UNITS
from pyxtviz.data.diagnostics.test_pvalues import test_pvalues as compute
from pyxtviz.draw.annotate import legend_below
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, p_text, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: The smallest p-value drawn; a smaller one is drawn here and written as "p < 0.001".
_FLOOR = 1e-4

register_messages(
    "viz",
    {
        "viz.label.tp_xlabel": {
            "en": "p-value (logarithmic scale)",
            "fr": "p-valeur (échelle log)",
        },
        "viz.label.tp_null": {"en": "H0: {null}", "fr": "H0 : {null}"},
        "viz.label.tp_not_run": {"en": "not run: {reason}", "fr": "non lancé : {reason}"},
        "viz.label.tp_level": {"en": "{pct:g} %", "fr": "{pct:g} %"},
        "viz.label.tp_reject": {
            "en": "rejects the null at {pct:g} %",
            "fr": "rejette l'hypothèse nulle à {pct:g} %",
        },
        "viz.label.tp_keep": {"en": "does not reject", "fr": "ne rejette pas"},
        "viz.label.tp_failed": {
            "en": "{n} tests could not be run",
            "fr": "{n} tests n'ont pas pu être lancés",
        },
        "viz.label.tp_units": {
            "en": "run on {shown} of {total} units (seed {seed})",
            "fr": "lancés sur {shown} unités sur {total} (graine {seed})",
        },
        "viz.label.tp_title": {
            "en": "{name}: {k} of {n} tests reject their null at {pct:g} %",
            "fr": "{name} : {k} tests sur {n} rejettent leur hypothèse nulle à {pct:g} %",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "What do several tests say at once about one variable (p-value dashboard)?",
        "fr": "Que disent plusieurs tests à la fois (tableau de bord des p-valeurs) ?",
    },
    summary="The p-value of several panel tests on one variable, each with its null hypothesis.",
    wave=2,
    gallery=(
        GalleryExample(
            "test_pvalues",
            "The p-value of unit-root and cross-sectional dependence tests on growth, each with "
            "its null hypothesis; the tests that need a strongly balanced panel say why they "
            "did not run.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("run_test", "list_tests"),
)


@register_kind("test_pvalues", SPEC)
def test_pvalues(
    panel: Any,
    variable: str | None = None,
    *,
    tests: Sequence[str] | None = None,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sample_seed: int = 0,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the p-value of several panel tests on one variable.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A numeric column; when omitted, the first numeric variable that changes over time.
    tests
        Names of the tests to run, in the order drawn (default: the unit-root tests that take one
        variable, then the tests of cross-sectional dependence); any test of ``list_tests()``
        whose ``inputs`` is ``"panel"``.
    level
        Level of the decision of each test, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Run the tests on a reproducible sample of this many units when the panel has more
        (default 200).
    sample_seed
        Seed of that sample.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the tests that
        reject.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Whether to show the key of the two kinds of dot (default: yes).

    Returns
    -------
    matplotlib.axes.Axes
        The axes the dots are drawn on.

    Raises
    ------
    VizError
        If ``level``, ``tests`` or ``max_units`` is invalid, ``panel`` is not a ``PanelData``, or no
        test could be run.
    """
    with open_canvas(
        "test_pvalues",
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
            tests=tests,
            level=level,
            lags=lags,
            max_units=max_units,
            sample_seed=sample_seed,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        n = len(data.names)
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.5 + 0.58 * n)
            )
        strong = canvas.colors[0]
        rows = np.arange(n)
        axes.set_xscale("log")
        axes.set_xlim(_FLOOR, 1.6)
        axes.axvspan(_FLOOR, data.level, color=theme_in_use.grid, alpha=0.6, linewidth=0, zorder=0)
        axes.axvline(data.level, color=theme_in_use.ink, linewidth=0.9, linestyle="--", zorder=2)
        axes.annotate(
            label("viz.label.tp_level", canvas.lang, pct=100 * data.level),
            xy=(data.level, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(3, -3),
            textcoords="offset points",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        for i in rows.tolist():
            if data.ran[i]:
                p = float(data.pvalue[i])
                rejects = bool(data.rejects[i])
                axes.plot(
                    [max(p, _FLOOR)],
                    [i - 0.12],
                    "o",
                    markersize=7,
                    markerfacecolor=strong if rejects else theme_in_use.background,
                    markeredgecolor=strong if rejects else theme_in_use.muted,
                    markeredgewidth=1.4,
                    clip_on=False,
                    zorder=4,
                )
                right = p < 0.3
                axes.annotate(
                    f"p {p_text(p)}",
                    xy=(max(p, _FLOOR), i - 0.12),
                    xytext=(9 if right else -9, 0),
                    textcoords="offset points",
                    ha="left" if right else "right",
                    va="center",
                    fontsize="small",
                    color=theme_in_use.ink,
                )
                text = label("viz.label.tp_null", canvas.lang, null=data.nulls[i])
            else:
                text = label("viz.label.tp_not_run", canvas.lang, reason=data.reasons[i])
            wrap_to_axes(
                axes.text(
                    0.01,
                    i + 0.3,
                    text,
                    transform=axes.get_yaxis_transform(),
                    ha="left",
                    va="center",
                    fontsize="x-small",
                    color=theme_in_use.muted,
                ),
                axes,
            )
        axes.set_ylim(n - 0.45, -0.6)
        axes.set_yticks(rows, list(data.names), fontsize="small")
        axes.grid(False, axis="y")
        axes.xaxis.set_major_locator(FixedLocator([_FLOOR, 1e-3, 1e-2, 1e-1, 1.0]))
        axes.xaxis.set_minor_locator(NullLocator())
        axes.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        axes.set_xlabel(label("viz.label.tp_xlabel", canvas.lang))
        if legend is not False:
            legend_below(
                axes,
                [
                    Patch(
                        facecolor=strong,
                        edgecolor="none",
                        label=label("viz.label.tp_reject", canvas.lang, pct=100 * data.level),
                    ),
                    Patch(
                        facecolor=theme_in_use.background,
                        edgecolor=theme_in_use.muted,
                        label=label("viz.label.tp_keep", canvas.lang),
                    ),
                ],
            )
        notes = [
            label(
                "viz.label.tp_units",
                canvas.lang,
                shown=data.selection.n_shown,
                total=data.selection.n_total,
                seed=data.selection.seed,
            )
            if data.selection.is_partial
            else "",
            label("viz.label.tp_failed", canvas.lang, n=n - data.n_run) if data.n_run < n else "",
        ]
        note = "; ".join(text for text in notes if text)
        headline = label(
            "viz.label.tp_title",
            canvas.lang,
            name=data.variable,
            k=data.n_reject,
            n=data.n_run,
            pct=100 * data.level,
        )
        canvas.default_title = "\n".join([headline, note]) if note else headline
        return axes


__all__ = ["test_pvalues"]
