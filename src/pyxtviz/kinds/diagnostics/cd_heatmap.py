"""``cd_heatmap``: which units move together (dependence between the units).

A square map of the correlations between every two units, each pair over the periods in which both
are observed, on one colour scale from -1 to 1 (blue to vermilion, readable by colour-blind
readers).  The title gives the mean correlation and the CD statistic of Pesaran with its p-value:
with independent units the cells are scattered around 0 and the statistic is small; a block of
strongly correlated units is a common shock or a cluster.  A grey cell is a pair with too few
common periods (or a constant series).  Of a panel with many units, a reproducible sample is drawn,
and the figure says so.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data._unit_pairs import MIN_OVERLAP
from pyxtviz.data.diagnostics.cd_heatmap import DEFAULT_SAMPLE
from pyxtviz.data.diagnostics.cd_heatmap import cd_heatmap as compute
from pyxtviz.draw.heat import draw_heat
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, sample_note

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.cdh_bar": {"en": "Correlation", "fr": "Corrélation"},
        "viz.label.cdh_axis": {"en": "Units", "fr": "Unités"},
        "viz.label.cdh_axis_sorted": {
            "en": "Units, the most correlated with the others first",
            "fr": "Unités, les plus corrélées aux autres d'abord",
        },
        "viz.label.cdh_title": {
            "en": "{name}: mean correlation between units {avg:.2f}, CD = {cd:.2f} (p = {p:.3f})",
            "fr": "{name} : corrélation moyenne entre unités {avg:.2f}, CD = {cd:.2f} "
            "(p = {p:.3f})",
        },
        "viz.label.cdh_title_none": {
            "en": "{name}: no pair of units has {m} periods in common",
            "fr": "{name} : aucune paire d'unités n'a {m} périodes en commun",
        },
        "viz.label.cdh_pairs": {
            "en": "{used} of {total} pairs have enough common periods",
            "fr": "{used} paires sur {total} ont assez de périodes en commun",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Which units are correlated with each other (cross-sectional dependence)?",
        "fr": "Quelles unités sont corrélées entre elles (dépendance transversale) ?",
    },
    summary="A map of the correlation between every two units, with the CD statistic of Pesaran.",
    wave=1,
    gallery=(
        GalleryExample(
            "cd_heatmap",
            "Correlation of income between every two countries, and the CD statistic of Pesaran "
            "in the title: the cells scatter around 0, as with independent countries.",
            ("income",),
            {"highlight": ["C03", "C17"]},
        ),
    ),
    options=("variables", "units", "time", "style"),
    default_sample=DEFAULT_SAMPLE,
    relies_on=("xtcorr", "pesaran_cd"),
)

#: With this many units or fewer, each row and column is named.
_NAMED_UP_TO = 40


@register_kind("cd_heatmap", SPEC)
def cd_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["unit", "correlation"] = "unit",
    min_overlap: int = MIN_OVERLAP,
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
    """Draw the correlation between every two units, and the CD statistic of Pesaran.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    sort
        ``"unit"`` (default: the order of the panel) or ``"correlation"`` (the units most
        correlated with the others first).
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units
        Labels of the units to draw instead of all of them, or one of ``"top"``, ``"bottom"``
        and ``"most_varying"``.
    sample
        Units drawn when the panel has more (a random sample fixed by ``seed``; default 60; at
        most 3 000 in all, the map having the square of that many cells).
    seed
        Seed of the sample.
    highlight
        Labels of units whose names are written in colour on the axes.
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
        Name of a palette; its diverging scale (blue to vermilion) is the colour of the map.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the colour bar is the key.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``sort`` or ``min_overlap`` is invalid, more than 3 000 units are asked for, or fewer
        than 3 units have a value.
    """
    with open_canvas(
        "cd_heatmap",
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
            sort=sort,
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
            side = 1.15 * theme_in_use.panel_height
            cast("Figure", canvas.fig).set_size_inches(side + 0.9, side)
        image, _ = draw_heat(
            axes,
            data.corr,
            cmap=canvas.diverging_cmap,
            vmin=-1.0,
            vmax=1.0,
            bad=theme_in_use.grid,
        )
        n = data.n_units
        if n <= _NAMED_UP_TO:
            names = [str(unit) for unit in data.labels]
            axes.set_xticks(range(n), names, rotation=90, fontsize="x-small")
            axes.set_yticks(range(n), names, fontsize="x-small")
            for i, row in enumerate(data.highlight.tolist()):
                colour = canvas.colors[(1 + i) % len(canvas.colors)]
                for tick in (axes.get_xticklabels()[row], axes.get_yticklabels()[row]):
                    tick.set_color(colour)
                    tick.set_fontweight("bold")
        else:
            axes.set_xticks([])
            axes.set_yticks([])
        axes.grid(False)
        axes.set_ylabel(
            label(
                "viz.label.cdh_axis_sorted" if sort == "correlation" else "viz.label.cdh_axis",
                canvas.lang,
            )
        )
        bar = axes.figure.colorbar(image, ax=axes, shrink=0.85, pad=0.02, fraction=0.045)
        bar.set_label(label("viz.label.cdh_bar", canvas.lang))
        bar.outline.set_visible(False)
        dependence = data.dependence
        notes = [
            sample_note(
                data.selection.n_shown, data.selection.n_total, data.selection.seed, canvas.lang
            ),
            label(
                "viz.label.cdh_pairs",
                canvas.lang,
                used=dependence.n_pairs,
                total=data.n_possible_pairs,
            )
            if dependence.n_pairs < data.n_possible_pairs
            else "",
        ]
        note = "; ".join(text for text in notes if text)
        if note:
            axes.text(
                0.0,
                -0.04 if n > _NAMED_UP_TO else -0.2,
                note,
                transform=axes.transAxes,
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
            )
        if dependence.n_pairs:
            canvas.default_title = label(
                "viz.label.cdh_title",
                canvas.lang,
                name=data.variable,
                avg=dependence.average,
                cd=dependence.cd,
                p=dependence.pvalue,
            )
        else:
            canvas.default_title = label(
                "viz.label.cdh_title_none",
                canvas.lang,
                name=data.variable,
                m=dependence.min_overlap,
            )
        return axes


__all__ = ["cd_heatmap"]
