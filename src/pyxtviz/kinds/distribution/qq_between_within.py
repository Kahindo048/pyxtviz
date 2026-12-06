"""``qq_between_within``: are the unit means and the deviations from them normal.

Two quantile-quantile plots side by side on the same scale: the standardised mean of each unit
(between) and the standardised deviations of the values from the mean of their unit (within),
against the quantiles of the normal distribution.  A normal sample lies on the line ``y = x``;
heavy tails bend the ends away from it.  Each plot gives its number of values, the skewness, the
excess kurtosis and the p-value of the Jarque-Bera test (the values of a panel are not independent:
read the p-value as a measure of the departure, not as a test of the panel).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.qq_between_within import qq_between_within as compute
from pyxtviz.draw.qq import draw_qq
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.qqbw_between": {"en": "Between units", "fr": "Entre unités"},
        "viz.label.qqbw_within": {"en": "Within units", "fr": "Au sein des unités"},
        "viz.label.qqbw_x": {"en": "Normal quantiles", "fr": "Quantiles de la loi normale"},
        "viz.label.qqbw_y": {"en": "Standardised values", "fr": "Valeurs standardisées"},
        "viz.label.qqbw_title": {
            "en": "Normality of {name}: unit means and deviations",
            "fr": "Normalité de {name} : moyennes des unités et écarts",
        },
    },
)

SPEC = VizSpec(
    family="distribution",
    level="figure",
    question={
        "en": "Are the unit means and the deviations within units normal?",
        "fr": "Les moyennes par unité et les écarts au sein sont-ils normaux ?",
    },
    summary="Quantile-quantile plots of the unit means and of the deviations from them.",
    wave=2,
    gallery=(
        GalleryExample(
            "qq_between_within",
            "Growth: the mean of each country, and the deviations of the years from it.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("between", "within", "jarque_bera"),
)


@register_kind("qq_between_within", SPEC)
def qq_between_within(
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
    """Draw the quantile-quantile plots of the unit means and of the within deviations.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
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
        If fewer than 8 unit means (or 8 deviations) are available, or a sample is constant.
    """
    with open_canvas(
        "qq_between_within",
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
            titles=[label(f"viz.label.qqbw_{part.kind}", canvas.lang) for part in data.panels],
            x_label=label("viz.label.qqbw_x", canvas.lang),
            y_label=label("viz.label.qqbw_y", canvas.lang),
            color=canvas.colors[0],
            line_color=theme_in_use.muted,
            text_color=theme_in_use.muted,
            lang=canvas.lang,
        )
        canvas.default_title = label("viz.label.qqbw_title", canvas.lang, name=data.variable)
        return fig


__all__ = ["qq_between_within"]
