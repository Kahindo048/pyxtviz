"""``parallel_coordinates``: the profile of each unit over several variables.

One vertical axis per variable and one line per unit: the line joins the standardised mean of the
unit on each variable (0 is the average unit, 1 is one standard deviation above).  Units with the
same profile run together; a unit that crosses the others is unusual.  The units are a sample
(40 by default); those named in ``highlight`` are drawn in colour.  Standardising puts variables in
different units of measure on one axis; it uses every unit of the panel, not only those drawn.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.relations.parallel_coordinates import DEFAULT_SAMPLE
from pyxtviz.data.relations.parallel_coordinates import parallel_coordinates as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.pc_y": {
            "en": "Mean of the unit, in standard deviations",
            "fr": "Moyenne de l'unité, en écarts-types",
        },
        "viz.label.pc_title": {
            "en": "Profile of the units over {k} variables",
            "fr": "Profil des unités sur {k} variables",
        },
    },
)

SPEC = VizSpec(
    family="relations",
    level="axes",
    question={
        "en": "What multivariate profile do the units have (parallel coordinates)?",
        "fr": "Quel profil multivarié ont les unités ?",
    },
    summary="One line per unit joining its standardised mean on each of several variables.",
    wave=3,
    gallery=(
        GalleryExample(
            "parallel_coordinates",
            "The profile of the countries on growth, income, wage and trade, with two in colour.",
            (["growth", "income", "wage", "trade"],),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("parallel_coordinates", SPEC)
def parallel_coordinates(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    time: Any = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw one line per unit through its standardised mean on each variable.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two numeric variables; when omitted, the first numeric variables that change over
        time (at most six).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"`` (ranked by the first variable).
    sample
        Number of units to draw (default 40).
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in colour (at most three).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; the colours of the highlighted units.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the highlighted units are named at the end of their line.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If fewer than two variables are given, or a variable has the same mean in every unit.
    """
    import matplotlib

    with open_canvas(
        "parallel_coordinates",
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
            variables,
            units=units,
            sample=sample,
            seed=seed,
            highlight=highlight,
            time=time,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        k = len(data.names)
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 1.1
            )
        base = matplotlib.rcParams["lines.linewidth"]
        marked = {int(code): i for i, code in enumerate(data.selection.highlight.tolist())}
        x = np.arange(k)
        colours = canvas.colors
        for row, code in enumerate(data.selection.codes.tolist()):
            if code in marked:
                continue
            axes.plot(
                x, data.z[row], color=theme_in_use.grey, linewidth=0.8 * base, alpha=0.7, zorder=2
            )
        for row, code in enumerate(data.selection.codes.tolist()):
            if code not in marked:
                continue
            colour = colours[(1 + marked[code]) % len(colours)]
            axes.plot(
                x,
                data.z[row],
                color=colour,
                linewidth=1.6 * base,
                marker="o",
                markersize=4,
                zorder=4,
            )
            seen = np.flatnonzero(np.isfinite(data.z[row]))
            if seen.size:
                axes.annotate(
                    str(data.labels[row]),
                    (x[seen[-1]], data.z[row][seen[-1]]),
                    xytext=(5, 0),
                    textcoords="offset points",
                    fontsize="small",
                    color=colour,
                    va="center",
                )
        axes.axhline(0.0, color=theme_in_use.ink, linewidth=0.8, linestyle=":", zorder=3)
        for position in range(k):
            axes.axvline(float(position), color=theme_in_use.muted, linewidth=0.8, zorder=1)
        axes.set_xticks(x, data.names)
        axes.set_xlim(-0.3, k - 1 + 0.3)
        axes.grid(axis="x", visible=False)
        axes.set_ylabel(label("viz.label.pc_y", canvas.lang))
        note = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if note:
            axes.set_title(note, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label("viz.label.pc_title", canvas.lang, k=k)
        return axes


__all__ = ["parallel_coordinates"]
