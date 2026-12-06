"""``attrition``: units observed, entries and exits, and the survival of the units.

Moved from ``pyxtpanel`` (its ``plot(kind="attrition")``): same name, same arguments, same look
under the theme ``paper``.  Three panels, so the figure is of level ``"figure"``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

from pyxtpanel.extend import Lang, register_messages

from pyxtviz.data.structure.attrition import attrition as compute
from pyxtviz.draw.time_axis import format_time_axis, time_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.attr_active": {"en": "Units observed", "fr": "Unités observées"},
        "viz.label.attr_entries": {"en": "entries", "fr": "entrées"},
        "viz.label.attr_exits": {"en": "exits", "fr": "sorties"},
        "viz.label.attr_flows": {"en": "Entries and exits", "fr": "Entrées et sorties"},
        "viz.label.attr_survival": {
            "en": "Share of units still observed",
            "fr": "Part des unités encore observées",
        },
        "viz.label.attr_life": {
            "en": "Periods since the first observation",
            "fr": "Périodes depuis la première observation",
        },
        "viz.label.attr_censored": {
            "en": "{n} units still observed in the last period (censored)",
            "fr": "{n} unités encore observées à la dernière période (censurées)",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="figure",
    question={
        "en": "How many units enter, leave and survive (Kaplan-Meier)?",
        "fr": "Combien d'unités entrent, sortent, survivent (Kaplan-Meier) ?",
    },
    summary="Units observed by period with entries and exits, and Kaplan-Meier survival.",
    wave=0,
    gallery=(
        GalleryExample(
            "attrition",
            "Units observed by year, entries and exits, and the Kaplan-Meier survival of the "
            "units.",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("attrition",),
)


@register_kind("attrition", SPEC)
def attrition(
    panel: Any,
    *,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the units observed in each period, the entries and exits, and the survival curve.

    The left panels use the table by period of ``PanelData.attrition()``; the right panel is its
    Kaplan-Meier curve of the observed life of the units, where a unit still observed in the last
    period is censored and not counted as an exit.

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
        Accepted for uniformity; the flows are named on the panel.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.
    """
    import matplotlib
    from matplotlib.ticker import MaxNLocator

    with open_canvas(
        "attrition",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        base = matplotlib.rcParams["lines.linewidth"]
        blue, orange, aqua = (canvas.colors[i % len(canvas.colors)] for i in range(3))
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 1.375 * theme_in_use.panel_height)
        grid = fig.add_gridspec(2, 2)
        top = fig.add_subplot(grid[0, 0])
        bottom = fig.add_subplot(grid[1, 0], sharex=top)
        side = fig.add_subplot(grid[:, 1])
        x = time_values(calendar, data.positions)

        top.plot(x, data.active, color=blue, linewidth=1.07 * base)
        top.fill_between(x, 0, data.active, color=blue, alpha=0.12, linewidth=0)
        top.set_ylabel(label("viz.label.attr_active", canvas.lang))
        top.set_ylim(bottom=0)
        top.tick_params(labelbottom=False)

        for flow, colour, index in ((data.entries, aqua, 2), (-data.exits, orange, 1)):
            hatch = canvas.hatch(index)  # a pattern too under mono and accessible
            bottom.fill_between(
                x,
                0,
                flow,
                step="mid",
                facecolor=colour,
                edgecolor=theme_in_use.ink if hatch else colour,
                alpha=0.85,
                linewidth=0,
                hatch=hatch,
            )
        bottom.axhline(0, color=theme_in_use.muted, linewidth=0.4 * base)
        bottom.set_ylabel(label("viz.label.attr_flows", canvas.lang))
        for text, height, colour, va in (
            ("viz.label.attr_entries", 0.93, aqua, "top"),
            ("viz.label.attr_exits", 0.07, orange, "bottom"),
        ):
            bottom.text(
                0.5,
                height,
                label(text, canvas.lang),
                transform=bottom.transAxes,
                ha="center",
                va=va,
                fontsize="small",
                color=colour,
            )
        bottom.set_xlabel(panel.time_name)
        format_time_axis(bottom, calendar)

        side.step(data.steps, data.survival, where="post", color=blue, linewidth=1.07 * base)
        side.set_ylim(0, 1.02)
        # centred under the narrow panel: in a large font it would run past the picture
        wrap_to_axes(side.set_xlabel(label("viz.label.attr_life", canvas.lang)), side)
        side.set_ylabel(label("viz.label.attr_survival", canvas.lang))
        side.xaxis.set_major_locator(MaxNLocator(integer=True))
        wrap_to_axes(
            side.text(
                0.03,
                0.04,
                label("viz.label.attr_censored", canvas.lang, n=data.n_censored),
                transform=side.transAxes,
                ha="left",
                va="bottom",
                fontsize="small",
                color=theme_in_use.ink,
            ),
            side,
        )
        return fig


__all__ = ["attrition"]
