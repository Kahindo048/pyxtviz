"""``residual_qq``: are the residuals normal (quantile-quantile plot, overall and within).

Two plots side by side on the same scale: the standardised residuals against the quantiles of the
normal distribution, as they are (overall) and once the mean of their unit is removed (within).  A
normal sample lies on the line ``y = x``; heavy tails bend the ends away from it, skewness bends
the whole curve.  Each plot gives its number of residuals, the skewness, the excess kurtosis and
the p-value of the Jarque-Bera test.  The residuals are a column of the panel: add the residuals of
the estimator to the panel (``PanelData.with_frame``) and name that column.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.residual_qq import residual_qq as compute
from pyxtviz.draw.qq import draw_qq
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.rqq_overall": {"en": "Overall", "fr": "Globaux"},
        "viz.label.rqq_within": {"en": "Within units", "fr": "Au sein des unités"},
        "viz.label.rqq_x": {"en": "Normal quantiles", "fr": "Quantiles de la loi normale"},
        "viz.label.rqq_y": {"en": "Standardised residuals", "fr": "Résidus standardisés"},
        "viz.label.rqq_title": {
            "en": "Normality of the residuals {name}",
            "fr": "Normalité des résidus {name}",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="figure",
    question={
        "en": "Are the residuals normal (quantile-quantile plot, overall and within)?",
        "fr": "Les résidus sont-ils normaux (graphique quantile-quantile, global et within) ?",
    },
    summary="Quantile-quantile plots of the residuals, as they are and within units.",
    wave=1,
    gallery=(
        GalleryExample(
            "residual_qq",
            "Growth of the gallery panel standing in for the residuals of a model: overall and "
            "within countries, against the normal distribution.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("jarque_bera",),
)


@register_kind("residual_qq", SPEC)
def residual_qq(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the quantile-quantile plots of the residuals, overall and within units.

    Parameters
    ----------
    panel
        The declared panel, with a column that holds the residuals.
    variable
        The column of residuals (required): add the residuals of the estimator to the panel with
        ``PanelData.with_frame`` and name that column.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the points.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the two plots are named above them.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If no column is named, fewer than 8 residuals (overall, or within units) are available,
        or a sample is constant.
    """
    with open_canvas(
        "residual_qq",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.68 * theme_in_use.width)
        draw_qq(
            fig,
            data.panels,
            titles=[label(f"viz.label.rqq_{part.kind}", canvas.lang) for part in data.panels],
            x_label=label("viz.label.rqq_x", canvas.lang),
            y_label=label("viz.label.rqq_y", canvas.lang),
            color=canvas.colors[0],
            line_color=theme_in_use.muted,
            text_color=theme_in_use.muted,
            lang=canvas.lang,
        )
        canvas.default_title = label("viz.label.rqq_title", canvas.lang, name=data.variable)
        return fig


__all__ = ["residual_qq"]
