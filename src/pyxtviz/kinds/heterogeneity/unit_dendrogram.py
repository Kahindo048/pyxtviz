"""``unit_dendrogram``: which units have trajectories that are close.

A tree of the units, the closest ones joined first (average linkage on the root mean square
distance between their trajectories, standardised by default so that the *shape* is compared, not
the level).  The horizontal axis is the distance at which branches join; the dashed line cuts the
tree into ``k`` clusters, which are given a colour each, on the names and on the branches.  Units
that join at a small distance move together.  A panel with many units draws a sample of 40.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.collections import LineCollection
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.heterogeneity.unit_dendrogram import DEFAULT_SAMPLE
from pyxtviz.data.heterogeneity.unit_dendrogram import unit_dendrogram as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

#: The most unit names written at the side before they are left out.
_NAMED_UP_TO = 60

register_messages(
    "viz",
    {
        "viz.label.ud_x": {
            "en": "Distance between trajectories",
            "fr": "Distance entre les trajectoires",
        },
        "viz.label.ud_note": {
            "en": "{k} clusters; distance: root mean square difference of {what}",
            "fr": "{k} groupes ; distance : écart quadratique moyen des {what}",
        },
        "viz.label.ud_shape": {
            "en": "standardised trajectories",
            "fr": "trajectoires standardisées",
        },
        "viz.label.ud_level": {"en": "trajectories", "fr": "trajectoires"},
        "viz.label.ud_title": {
            "en": "Units with similar trajectories of {name}",
            "fr": "Unités aux trajectoires voisines de {name}",
        },
    },
)

SPEC = VizSpec(
    family="heterogeneity",
    level="axes",
    question={
        "en": "Which units have close trajectories (dendrogram)?",
        "fr": "Quelles unités ont des trajectoires voisines (dendrogramme) ?",
    },
    summary="A clustering tree of the units by the closeness of their trajectories.",
    wave=3,
    gallery=(
        GalleryExample(
            "unit_dendrogram",
            "The 40 countries whose growth moves together, cut into four clusters.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
)


@register_kind("unit_dendrogram", SPEC)
def unit_dendrogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 4,
    shape: bool = True,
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
    """Draw the clustering tree of the units by the closeness of their trajectories.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    k
        Clusters cut from the tree, from 1 to 12 (default 4).
    shape
        Standardise each trajectory first, so that the shapes are compared (default ``True``).
    units
        ``None`` for a sample, a list of unit labels, or ``"random"``, ``"top"``, ``"bottom"``,
        ``"most_varying"``.
    sample
        Number of units in the tree (default 40).
    seed
        Seed of the random draw.
    highlight
        Labels of units whose name is drawn in bold (at most three).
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
        Name of a palette, a list of colours or a ``Palette``; one colour per cluster.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the clusters are told apart by their colour.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the tree is drawn on.

    Raises
    ------
    VizError
        If ``k`` is not from 1 to 12, or fewer than 3 units are observed often enough.
    """
    import matplotlib

    with open_canvas(
        "unit_dendrogram",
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
            k=k,
            shape=shape,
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
        n = data.labels.size
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, max(theme_in_use.panel_height, 1.3 + 0.2 * min(n, 80))
            )
        base = matplotlib.rcParams["lines.linewidth"]
        palette_colours = canvas.colors
        colour_of = {
            c: palette_colours[(c - 1) % len(palette_colours)] for c in range(1, data.k + 1)
        }
        rows = (data.icoord - 5.0) / 10.0  # the leaves are at 5, 15, 25...: row 0, 1, 2...
        segments, colours = [], []
        for y4, d4 in zip(rows, data.dcoord, strict=True):
            segments.append(np.c_[d4, y4])
            middle = int(round(float((y4[0] + y4[3]) / 2)))
            below_cut = float(np.max(d4)) <= data.cut
            colours.append(
                colour_of[int(data.cluster[min(max(middle, 0), n - 1)])]
                if below_cut
                else theme_in_use.muted
            )
        axes.add_collection(
            LineCollection(segments, colors=colours, linewidths=1.2 * base, zorder=3)
        )
        axes.axvline(data.cut, color=theme_in_use.ink, linewidth=0.8, linestyle="--", zorder=2)
        axes.set_xlim(0, float(np.max(data.dcoord)) * 1.04)
        axes.set_ylim(n - 0.5, -0.5)
        bold = {int(c) for c in data.selection.highlight.tolist()}
        if n <= _NAMED_UP_TO:
            axes.set_yticks(
                range(n), [str(u) for u in data.labels], fontsize="x-small" if n > 24 else None
            )
            for tick, c, code in zip(axes.get_yticklabels(), data.cluster, data.codes, strict=True):
                tick.set_color(colour_of[int(c)])
                if int(code) in bold:
                    tick.set_fontweight("bold")
        else:
            axes.set_yticks([])
        axes.grid(axis="y", visible=False)
        axes.set_xlabel(label("viz.label.ud_x", canvas.lang))
        axes.annotate(
            label(
                "viz.label.ud_note",
                canvas.lang,
                k=data.k,
                what=label(
                    "viz.label.ud_shape" if data.shape else "viz.label.ud_level", canvas.lang
                ),
            ),
            (1.0, 0.0),
            xycoords="axes fraction",
            xytext=(0, -34),
            textcoords="offset points",
            ha="right",
            va="top",
            fontsize="small",
            color=theme_in_use.muted,
        )
        sample_text = sample_note(
            data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
        )
        if sample_text:
            axes.set_title(sample_text, loc="right", fontsize="small", color=theme_in_use.muted)
        canvas.default_title = label("viz.label.ud_title", canvas.lang, name=data.variable)
        return axes


__all__ = ["unit_dendrogram"]
