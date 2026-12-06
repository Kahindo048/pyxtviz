"""``cd_histogram``: how the correlations between pairs of units are distributed.

The number of pairs of units in each band of correlation, from -1 to 1, with a dotted line at 0
(where the correlations are centred when the units are independent) and a line at the mean.  The
title gives the mean correlation and the CD statistic of Pesaran with its p-value.  A histogram
shifted to one side shows a common shock, a heavy tail clusters of units.  The correlations of the
units named in ``highlight`` with all the others are drawn as ticks under the bars, in colour.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.patches import Patch
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.cd_histogram import DEFAULT_SAMPLE
from pyxtviz.data.diagnostics.cd_histogram import cd_histogram as compute
from pyxtviz.draw.annotate import corner_note
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cdhist_xlabel": {
            "en": "Correlation between two units",
            "fr": "Corrélation entre deux unités",
        },
        "viz.label.cdhist_ylabel": {"en": "Pairs of units", "fr": "Paires d'unités"},
        "viz.label.cdhist_mean": {"en": "mean {avg:.2f}", "fr": "moyenne {avg:.2f}"},
        "viz.label.cdhist_pairs": {
            "en": "{used} of {total} pairs have enough common periods",
            "fr": "{used} paires sur {total} ont assez de périodes en commun",
        },
        "viz.label.cdhist_title": {
            "en": "{name}: mean correlation between units {avg:.2f}, CD = {cd:.2f} (p = {p:.3f})",
            "fr": "{name} : corrélation moyenne entre unités {avg:.2f}, CD = {cd:.2f} "
            "(p = {p:.3f})",
        },
        "viz.label.cdhist_title_none": {
            "en": "{name}: no pair of units has {m} periods in common",
            "fr": "{name} : aucune paire d'unités n'a {m} périodes en commun",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "How are the correlations between pairs of units distributed (CD statistic)?",
        "fr": "Comment se distribuent les corrélations par paire d'unités (statistique CD) ?",
    },
    summary="The pairs of units by correlation, with the CD statistic of Pesaran in the title.",
    wave=2,
    gallery=(
        GalleryExample(
            "cd_histogram",
            "The correlation of income between every two countries, centred near 0 as with "
            "independent countries, with the correlations of two countries marked below.",
            ("income",),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("pesaran_cd",),
)


@register_kind("cd_histogram", SPEC)
def cd_histogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    min_overlap: int = 3,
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
    """Draw the distribution of the correlations between pairs of units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units
        Labels of the units to use instead of a sample, or one of ``"top"``, ``"bottom"`` and
        ``"most_varying"``.
    sample
        Units used when the panel has more (a random sample fixed by ``seed``; default 300).
    seed
        Seed of the sample.
    highlight
        Labels of units whose correlations with the others are marked under the bars, in colour.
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
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars, the
        next ones the highlighted units.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Whether to name the highlighted units in a key (default: yes when there are any).

    Returns
    -------
    matplotlib.axes.Axes
        The axes the histogram is drawn on.

    Raises
    ------
    VizError
        If ``min_overlap`` is invalid, more than 3 000 units are asked for, or fewer than 3 units
        have a value.
    """
    with open_canvas(
        "cd_histogram",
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
            min_overlap=min_overlap,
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
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height * 0.95
            )
        colour = canvas.colors[0]
        width = float(data.edges[1] - data.edges[0])
        axes.bar(
            data.edges[:-1],
            data.counts,
            width=width,
            align="edge",
            color=colour,
            alpha=0.85,
            zorder=3,
        )
        top = max(float(np.max(data.counts)), 1.0)
        axes.set_xlim(-1, 1)
        axes.set_ylim(-0.07 * top * (1 if data.highlight_labels.size else 0), top * 1.12)
        axes.axvline(0.0, color=theme_in_use.muted, linewidth=0.9, linestyle=":", zorder=4)
        handles = []
        for i, (name, corr) in enumerate(
            zip(data.highlight_labels, data.highlight_corr, strict=True)
        ):
            shade = canvas.colors[(1 + i) % len(canvas.colors)]
            axes.vlines(
                corr[np.isfinite(corr)], -0.065 * top, -0.005 * top, color=shade, linewidth=0.8
            )
            handles.append(Patch(color=shade, label=str(name)))
        if np.isfinite(data.average):
            axes.axvline(data.average, color=theme_in_use.ink, linewidth=1.1, zorder=5)
            axes.annotate(
                label("viz.label.cdhist_mean", canvas.lang, avg=data.average),
                xy=(data.average, 0.97),
                xycoords=("data", "axes fraction"),
                xytext=(4 if data.average >= 0 else -4, 0),
                textcoords="offset points",
                ha="left" if data.average >= 0 else "right",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        if handles and legend is not False:
            axes.legend(handles=handles, loc="upper left", frameon=False)
        axes.set_xlabel(label("viz.label.cdhist_xlabel", canvas.lang))
        axes.set_ylabel(label("viz.label.cdhist_ylabel", canvas.lang))
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
            ),
            label(
                "viz.label.cdhist_pairs",
                canvas.lang,
                used=data.n_pairs,
                total=data.n_possible_pairs,
            )
            if data.n_pairs < data.n_possible_pairs
            else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            corner_note(axes, note, color=theme_in_use.muted)
        if data.n_pairs:
            canvas.default_title = label(
                "viz.label.cdhist_title",
                canvas.lang,
                name=data.variable,
                avg=data.average,
                cd=data.cd,
                p=data.pvalue,
            )
        else:
            canvas.default_title = label(
                "viz.label.cdhist_title_none",
                canvas.lang,
                name=data.variable,
                m=data.min_overlap,
            )
        return axes


__all__ = ["cd_histogram"]
