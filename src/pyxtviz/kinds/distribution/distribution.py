"""``distribution``: how a variable spreads between units and within units.

Moved from ``pyxtpanel`` (its ``plot(kind="distribution")``): same name, same arguments, same
look under the theme ``paper``.  Two panels, so the figure is of level ``"figure"``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.distributions.distribution import DistributionData, check_style
from pyxtviz.data.distributions.distribution import distribution as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.dist_between": {
            "en": "Between: one point per unit (unit means)",
            "fr": "Entre : un point par unité (moyennes par unité)",
        },
        "viz.label.dist_within": {
            "en": "Within: x − unit mean + overall mean",
            "fr": "Intra : x − moyenne de l'unité + moyenne globale",
        },
        "viz.label.dist_units": {"en": "Units", "fr": "Unités"},
        "viz.label.dist_observations": {"en": "Observations", "fr": "Observations"},
        "viz.label.dist_sd": {"en": "s.d. {sd:.3g}", "fr": "écart type {sd:.3g}"},
    },
)

SPEC = VizSpec(
    family="distribution",
    level="figure",
    question={
        "en": "How is a variable distributed between units and within units?",
        "fr": "Comment une variable se distribue-t-elle entre les unités et au sein des unités ?",
    },
    summary="Distribution of a variable between units and within units.",
    wave=0,
    gallery=(
        GalleryExample(
            "distribution",
            "Histograms of the unit means (one point per unit) and of the within values.",
            ("growth",),
            {},
        ),
        GalleryExample(
            "distribution_box", "The same two samples as box plots.", ("growth",), {"style": "box"}
        ),
    ),
    options=("variables", "style"),
    relies_on=("xtsum",),
)


@register_kind("distribution", SPEC)
def distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    style: Literal["hist", "box"] = "hist",
    bins: int = 30,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Histograms (or boxes) of the unit means and of the within values of a variable.

    The within values are shifted by the overall mean, as in ``xtsum``, so that both panels share
    the scale of the variable.  Each panel says its standard deviation.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Name of a numeric variable or a Stata-style term; when omitted, the first numeric variable
        that changes over time.
    style
        ``"hist"`` (histograms, default) or ``"box"`` (box plots).
    bins
        Number of bins of each histogram (``style="hist"``).
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        Accepted for uniformity; the panels carry their own titles.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If ``style`` is not ``"hist"`` or ``"box"``, or ``bins`` is not a positive integer.
    """
    with open_canvas(
        "distribution",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        chosen = check_style(style, bins, canvas.lang)
        data = compute(panel, variable, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.94 * theme_in_use.panel_height)
        axes = fig.subplots(1, 2, sharex=(chosen == "hist"))
        parts = (
            ("between", data.between, canvas.colors[0], "viz.label.dist_units", data.sd_between),
            (
                "within",
                data.within,
                canvas.colors[1 % len(canvas.colors)],
                "viz.label.dist_observations",
                data.sd_within,
            ),
        )
        for ax, (part, sample, colour, ylabel, sd) in zip(axes, parts, strict=True):
            _draw_part(ax, sample, colour, chosen, bins, data, label(ylabel, canvas.lang))
            wrap_to_axes(
                ax.set_title(
                    label(f"viz.label.dist_{part}", canvas.lang), color=theme_in_use.muted
                ),
                ax,
            )
            corner_note(
                ax, label("viz.label.dist_sd", canvas.lang, sd=sd), color=theme_in_use.muted
            )
        return fig


def _draw_part(
    ax: Axes, sample: Any, colour: str, style: str, bins: int, data: DistributionData, ylabel: str
) -> None:
    import matplotlib

    ink = matplotlib.rcParams["text.color"]
    muted = matplotlib.rcParams["xtick.color"]
    if style == "hist":
        ax.hist(sample, bins=bins, color=colour, alpha=0.85, edgecolor="white", linewidth=0.5)
        ax.set_ylabel(ylabel)
        ax.set_xlabel(data.variable)
        ax.grid(axis="x", visible=False)
        return
    options: dict[str, Any] = {
        "patch_artist": True,
        "boxprops": {"facecolor": colour, "alpha": 0.6, "edgecolor": ink},
        "medianprops": {"color": ink},
        "flierprops": {"markersize": 2.5, "markeredgecolor": muted},
    }
    try:  # matplotlib >= 3.10 names the direction; older versions use vert=False
        ax.boxplot(sample, orientation="horizontal", **options)
    except TypeError:
        ax.boxplot(sample, vert=False, **options)
    ax.set_yticks([])
    ax.set_xlabel(data.variable)


__all__ = ["distribution"]
