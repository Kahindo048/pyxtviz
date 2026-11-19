"""``gap_types``: which units have gaps, a late entry or an early exit.

Two panels.  On the left, the share of the units of each *type*: complete, late entry, early exit,
internal gap, or a combination of them, the most frequent first.  On the right, how long the
internal gaps are (the periods missing in a row).  The figure is the typology of
``PanelData.gap_types()`` of ``pyxtpanel`` (Stata's ``tsreport`` lists the gaps without sorting
them into types).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.gap_types import COMPLETE, FLAGS
from pyxtviz.data.structure.gap_types import gap_types as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.gap_complete": {"en": "complete", "fr": "complète"},
        "viz.label.gap_late_entry": {"en": "late entry", "fr": "entrée tardive"},
        "viz.label.gap_early_exit": {"en": "early exit", "fr": "sortie précoce"},
        "viz.label.gap_internal_gap": {"en": "internal gap", "fr": "trou interne"},
        "viz.label.gap_share": {"en": "Share of the units (%)", "fr": "Part des unités (%)"},
        "viz.label.gap_bar": {"en": "{n} ({share:.0f} %)", "fr": "{n} ({share:.0f} %)"},
        "viz.label.gap_lengths": {
            "en": "Length of the internal gaps",
            "fr": "Longueur des trous internes",
        },
        "viz.label.gap_length_axis": {
            "en": "Periods missing in a row",
            "fr": "Périodes manquantes à la suite",
        },
        "viz.label.gap_count_axis": {"en": "Number of gaps", "fr": "Nombre de trous"},
        "viz.label.gap_none": {"en": "No internal gap", "fr": "Aucun trou interne"},
        "viz.label.gap_title": {
            "en": "{incomplete} of {n} units are not observed in all {periods} periods",
            "fr": "{incomplete} unités sur {n} ne sont pas observées aux {periods} périodes",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="figure",
    question={
        "en": "Which units have gaps, a late entry or an early exit?",
        "fr": "Quelles unités ont des trous, une entrée tardive, une sortie précoce ?",
    },
    summary="Share of the units by type of absence, and the length of the internal gaps.",
    wave=1,
    gallery=(
        GalleryExample(
            "gap_types",
            "Which units are not observed in every period: the types of absence, and how long "
            "the gaps last.",
            (),
            {},
        ),
    ),
    options=("style",),
    relies_on=("gap_types",),
    stata="tsreport",
)


def type_label(kind: str, lang: Lang) -> str:
    """Return the name of a type in the language: its parts joined with ``" + "``."""
    parts = [COMPLETE] if kind == COMPLETE else [f for f in FLAGS if f in kind.split("+")]
    return " + ".join(label(f"viz.label.gap_{part}", lang) for part in parts)


@register_kind("gap_types", SPEC)
def gap_types(
    panel: ExtendedPanelLike,
    *,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the types of absence of the units and the length of the internal gaps.

    Parameters
    ----------
    panel
        The declared panel.
    figsize
        ``(width, height)`` in inches (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title (how many units are not observed in every period),
        a text, or ``""`` for none.
    legend
        Accepted for uniformity; the bars are named on the axis and need no legend.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.
    """
    with open_canvas(
        "gap_types",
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
        fig = cast("Figure", canvas.fig)
        if figsize is None:
            fig.set_size_inches(theme_in_use.width, 0.9 * theme_in_use.panel_height)
        left, right = fig.subplots(1, 2, gridspec_kw={"width_ratios": [3, 2]})

        k = len(data.types)
        percent = 100.0 * data.share
        colours = [
            theme_in_use.grey if kind == COMPLETE else canvas.colors[0] for kind in data.types
        ]
        left.barh(np.arange(k), percent, color=colours, height=0.65)
        left.set_yticks(np.arange(k), [type_label(kind, canvas.lang) for kind in data.types])
        left.invert_yaxis()
        left.set_xlim(0, max(100.0 * float(data.share.max()) * 1.4, 1.0))
        left.set_xlabel(label("viz.label.gap_share", canvas.lang))
        left.grid(axis="y", visible=False)
        for i in range(k):
            left.text(
                percent[i],
                i,
                " "
                + label("viz.label.gap_bar", canvas.lang, n=int(data.units[i]), share=percent[i]),
                va="center",
                ha="left",
                fontsize="small",
                color=theme_in_use.muted,
            )

        right.set_title(
            label("viz.label.gap_lengths", canvas.lang),
            loc="left",
            fontsize="small",
            color=theme_in_use.muted,
        )
        if data.n_gaps:
            right.bar(
                data.gap_lengths,
                data.gap_counts,
                width=0.7,
                color=canvas.colors[1 % len(canvas.colors)],
            )
            right.set_xlabel(label("viz.label.gap_length_axis", canvas.lang))
            right.set_ylabel(label("viz.label.gap_count_axis", canvas.lang))
            longest = float(np.max(data.gap_lengths))
            right.set_xlim(0.4, max(longest, 3.0) + 0.6)  # room for a lone bar
            right.xaxis.set_major_locator(MaxNLocator(integer=True))
            right.yaxis.set_major_locator(MaxNLocator(integer=True))
            right.grid(axis="x", visible=False)
        else:
            right.set_xticks([])
            right.set_yticks([])
            right.text(
                0.5,
                0.5,
                label("viz.label.gap_none", canvas.lang),
                transform=right.transAxes,
                ha="center",
                va="center",
                color=theme_in_use.muted,
            )
        canvas.default_title = label(
            "viz.label.gap_title",
            canvas.lang,
            incomplete=data.n_units - data.n_complete,
            n=data.n_units,
            periods=data.n_periods,
        )
        return fig


__all__ = ["gap_types"]
