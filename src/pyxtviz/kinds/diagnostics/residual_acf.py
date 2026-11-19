"""``residual_acf``: the autocorrelation of the residuals within the units.

Two graphs side by side, on the same scale: the autocorrelation of the residuals by lag (about 0
at every lag when the errors are independent), and that of their first differences (about -1/2 at
lag 1 and 0 beyond when the errors are independent), with the grey band of a zero autocorrelation.
The title gives the slope test of the Wooldridge type on the differences: the slope of the
differences on their lag against -1/2, with a covariance clustered by unit.  It is applied to the
differences of the residuals you give, so it is a diagnostic, not Stata's ``xtserial``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.residual_acf import residual_acf as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, p_text

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.racf_x": {"en": "Lag (periods)", "fr": "Retard (périodes)"},
        "viz.label.racf_y": {"en": "Autocorrelation", "fr": "Autocorrélation"},
        "viz.label.racf_left": {"en": "residuals", "fr": "résidus"},
        "viz.label.racf_right": {
            "en": "first differences of the residuals",
            "fr": "différences premières des résidus",
        },
        "viz.label.racf_expected": {
            "en": "independent errors: -0.5",
            "fr": "erreurs indépendantes : -0,5",
        },
        "viz.label.racf_slope": {
            "en": "slope {slope:.2f} (se {se:.2f}) against -0.5",
            "fr": "pente {slope:.2f} (es {se:.2f}) contre -0,5",
        },
        "viz.label.racf_title": {
            "en": "{name}: autocorrelation of the residuals, slope test F(1, {df}) = {stat:.2f} "
            "(p {p})",
            "fr": "{name} : autocorrélation des résidus, test de la pente F(1, {df}) = {stat:.2f} "
            "(p {p})",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="figure",
    question={
        "en": "Are the residuals autocorrelated within the units?",
        "fr": "Les résidus sont-ils autocorrélés au sein des unités ?",
    },
    summary="The autocorrelation of the residuals and of their differences, and a slope test.",
    wave=3,
    gallery=(
        GalleryExample(
            "residual_acf",
            "The autocorrelation of growth within the countries by lag, and that of its first "
            "differences, which independent errors put near -0.5 at lag 1.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("wooldridge", "autocorr"),
)


@register_kind("residual_acf", SPEC)
def residual_acf(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the autocorrelation of the residuals and of their first differences.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals (added to the panel with ``with_frame``); when omitted, the first
        numeric variable that changes over time.
    max_lag
        Largest lag, from 1 to 20 (default 8).
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the graphs are named above them.

    Returns
    -------
    matplotlib.figure.Figure
        The figure with its two graphs.

    Raises
    ------
    VizError
        If ``max_lag`` is invalid, no unit has two consecutive observations, or the first
        differences are all zero.
    """
    with open_canvas(
        "residual_acf",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, max_lag=max_lag, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.5 * theme_in_use.width)
        left, right = fig.subplots(1, 2, sharey=True, gridspec_kw={"wspace": 0.12})
        colour = canvas.colors[0]
        for axes, part, key in (
            (left, data.levels, "viz.label.racf_left"),
            (right, data.differences, "viz.label.racf_right"),
        ):
            lags = part.lags.astype(float)
            axes.fill_between(
                lags,
                -part.band,
                part.band,
                step="mid",
                color=theme_in_use.grey,
                alpha=0.35,
                linewidth=0,
                zorder=1.5,
            )
            axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, zorder=2)
            axes.bar(lags, np.nan_to_num(part.overall), width=0.5, color=colour, zorder=4)
            axes.set_xticks(lags)
            axes.set_ylim(-1.05, 1.05)
            axes.set_xlabel(label("viz.label.racf_x", canvas.lang))
            axes.set_title(
                label(key, canvas.lang), loc="left", fontsize="small", color=theme_in_use.muted
            )
        left.set_ylabel(label("viz.label.racf_y", canvas.lang))
        _expected(right, theme_in_use.ink, label("viz.label.racf_expected", canvas.lang))
        right.annotate(
            label("viz.label.racf_slope", canvas.lang, slope=data.test.slope, se=data.test.stderr),
            xy=(0.98, 0.04),
            xycoords="axes fraction",
            ha="right",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        canvas.default_title = label(
            "viz.label.racf_title",
            canvas.lang,
            name=data.variable,
            df=data.test.n_units - 1,
            stat=data.test.statistic,
            p=p_text(data.test.pvalue),
        )
        return fig


def _expected(axes: Axes, colour: str, text: str) -> None:
    """Mark the first autocorrelation that independent errors leave in the differences."""
    axes.hlines(-0.5, 0.55, 1.45, color=colour, linewidth=1.4, linestyle=":", zorder=5)
    axes.annotate(
        text,
        xy=(1.5, -0.5),
        xytext=(3, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize="small",
        color=colour,
    )


__all__ = ["residual_acf"]
