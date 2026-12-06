"""``balance_cost``: what each way of balancing the panel keeps.

Moved from ``pyxtpanel`` (its ``plot(kind="balance_cost")``): same name, same arguments, same look
under the theme ``paper``.  Two panels, so the figure is of level ``"figure"``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import Lang, register_messages

from pyxtviz.data.structure.balance_cost import balance_cost as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cost_units": {"en": "units", "fr": "unités"},
        "viz.label.cost_obs": {"en": "observations", "fr": "observations"},
        "viz.label.cost_share": {"en": "Share of the panel kept", "fr": "Part du panel conservée"},
        "viz.label.cost_k": {
            "en": "Minimum observations per unit, k",
            "fr": "Observations minimales par unité, k",
        },
        "viz.label.cost_length": {
            "en": "Length of the window (periods)",
            "fr": "Longueur de la fenêtre (périodes)",
        },
        "viz.label.cost_thresholds": {
            "en": "Keep units with T_i >= k",
            "fr": "Garder les unités avec T_i >= k",
        },
        "viz.label.cost_windows": {
            "en": "Balanced window of consecutive periods",
            "fr": "Fenêtre cylindrée de périodes consécutives",
        },
        "viz.label.cost_largest": {
            "en": "largest block: {units} units x {periods} periods",
            "fr": "plus grand bloc : {units} unités x {periods} périodes",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="figure",
    question={
        "en": "What does balancing cost: units and observations kept by threshold and by window?",
        "fr": "Que coûte le cylindrage : unités et observations gardées par seuil et par fenêtre ?",
    },
    summary="Share of units and observations kept by each minimum length and window.",
    wave=0,
    gallery=(
        GalleryExample(
            "balance_cost",
            "What balancing the panel keeps: by minimum length k (left) and by window (right).",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("balance_cost",),
    stata="xtbalfront (SSC)",
)


@register_kind("balance_cost", SPEC)
def balance_cost(
    panel: Any,
    *,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the cost of balancing: the minimum-length rule and the balanced windows.

    Left: units and observations kept when only units with at least ``k`` observations stay (the
    panel is still unbalanced).  Right: the best window of consecutive periods of each length,
    which gives a balanced panel; the largest balanced block (most observations) is marked.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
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
        Accepted for uniformity; the curves are named on the left panel.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.
    """
    import matplotlib
    from matplotlib.ticker import MaxNLocator

    with open_canvas(
        "balance_cost",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, lang=canvas.lang)
        theme_in_use = canvas.theme
        base = matplotlib.rcParams["lines.linewidth"]
        blue, orange = (canvas.colors[i % len(canvas.colors)] for i in range(2))
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 1.03 * theme_in_use.panel_height)
        left, right = fig.subplots(1, 2, sharey=True)
        left.step(data.k, data.units_share, where="post", color=blue, linewidth=1.07 * base)
        left.step(data.k, data.obs_share, where="post", color=orange, linewidth=1.07 * base)
        left.set_xlabel(label("viz.label.cost_k", canvas.lang))
        left.set_ylabel(label("viz.label.cost_share", canvas.lang))
        left.set_title(
            label("viz.label.cost_thresholds", canvas.lang),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        left.set_ylim(0, 1.03)
        left.xaxis.set_major_locator(MaxNLocator(integer=True))

        right.plot(data.lengths, data.window_units_share, color=blue, linewidth=1.07 * base)
        right.plot(data.lengths, data.window_obs_share, color=orange, linewidth=1.07 * base)
        right.set_xlabel(label("viz.label.cost_length", canvas.lang))
        right.set_title(
            label("viz.label.cost_windows", canvas.lang),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        right.xaxis.set_major_locator(MaxNLocator(integer=True))
        right.scatter(
            [data.block_periods],
            [data.block_share],
            color=theme_in_use.ink,
            s=22,
            zorder=5,
            edgecolors=theme_in_use.background,
            linewidths=0.8,
        )
        right.text(
            0.98,
            0.96,
            label(
                "viz.label.cost_largest",
                canvas.lang,
                units=data.block_units,
                periods=data.block_periods,
            ),
            transform=right.transAxes,
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.ink,
        )
        end = float(data.k[-1])
        for text, y, colour in (
            ("viz.label.cost_units", 0.06, blue),
            ("viz.label.cost_obs", 0.0, orange),
        ):
            left.text(
                end * 0.55,
                y,
                label(text, canvas.lang),
                ha="left",
                va="bottom",
                fontsize="small",
                color=colour,
            )
        return fig


__all__ = ["balance_cost"]
