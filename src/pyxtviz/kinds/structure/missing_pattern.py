"""``missing_pattern``: which variables are missing together, and how many times.

An UpSet-style figure.  Each column of the dot matrix is a *pattern* of missing values: a dot is
filled where the variable is missing in the pattern, and the filled dots of a pattern are joined.
The bars above count the rows of each pattern, the bars on the right count the missing values of
each variable.  Rows where nothing is missing are not a pattern: they are counted in the note.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.missing_pattern import missing_pattern as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label, wrap_to_axes

if TYPE_CHECKING:
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.mp_rows": {"en": "Rows", "fr": "Lignes"},
        "viz.label.mp_missing": {"en": "Missing values", "fr": "Valeurs manquantes"},
        "viz.label.mp_note": {
            "en": "{complete} of {rows} rows are complete.{more}",
            "fr": "{complete} lignes sur {rows} sont complètes.{more}",
        },
        "viz.label.mp_more": {
            "en": " {patterns} rarer patterns ({n} rows) are not drawn.",
            "fr": " {patterns} combinaisons plus rares ({n} lignes) ne sont pas dessinées.",
        },
        "viz.label.mp_never": {
            "en": " Never missing: {names}.",
            "fr": " Jamais manquantes : {names}.",
        },
        "viz.label.mp_none": {
            "en": "No value of {names} is missing",
            "fr": "Aucune valeur de {names} ne manque",
        },
        "viz.label.mp_title": {
            "en": "Patterns of missing values",
            "fr": "Combinaisons de valeurs manquantes",
        },
    },
)

SPEC = VizSpec(
    family="structure",
    level="figure",
    question={
        "en": "Which combinations of variables are missing together, and how many times?",
        "fr": "Quelles combinaisons de variables manquent ensemble, et combien de fois ?",
    },
    summary="Rows counted by pattern of missing variables, with the missing values of each.",
    wave=2,
    gallery=(
        GalleryExample(
            "missing_pattern",
            "The combinations of wage, trade and the other variables that are missing together.",
            (["growth", "income", "wage", "trade"],),
            {},
        ),
    ),
    options=("variables", "time", "style"),
    relies_on=("missing_report",),
)


@register_kind("missing_pattern", SPEC)
def missing_pattern(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    time: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Figure:
    """Draw the patterns of missing variables and the number of rows of each.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).  A variable never missing is named in the note.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    figsize
        ``(width, height)`` in inches of the new figure.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first colour is the bars.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the figure has no legend.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; save it with :func:`pyxtviz.save_figure`.

    Raises
    ------
    VizError
        If the panel has no numeric variable or the time window holds no observation.
    """
    with open_canvas(
        "missing_pattern",
        level="figure",
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variables, time=time, lang=canvas.lang)
        theme_in_use = canvas.theme
        fig = cast("Figure", canvas.fig)
        canvas.default_title = label("viz.label.mp_title", canvas.lang)
        never = (
            label("viz.label.mp_never", canvas.lang, names=", ".join(data.complete_variables))
            if data.complete_variables and data.any_missing
            else ""
        )
        if not data.any_missing:
            axes = fig.subplots()
            axes.set_axis_off()
            axes.text(
                0.5,
                0.5,
                label("viz.label.mp_none", canvas.lang, names=", ".join(data.complete_variables)),
                ha="center",
                va="center",
                transform=axes.transAxes,
                color=theme_in_use.muted,
            )
            return fig
        k, m = len(data.names), data.counts.size
        if figsize is None:
            fig.set_size_inches(
                theme_in_use.width, max(0.7 * theme_in_use.panel_height, 2.6 + 0.24 * k)
            )
        grid = fig.add_gridspec(2, 2, width_ratios=[4.0, 1.5], height_ratios=[2.2, max(k, 2) * 0.6])
        bars = fig.add_subplot(grid[0, 0])
        matrix = fig.add_subplot(grid[1, 0], sharex=bars)
        marginal = fig.add_subplot(grid[1, 1], sharey=matrix)
        side = fig.add_subplot(grid[0, 1])
        side.set_axis_off()
        x = np.arange(m)
        bars.bar(x, data.counts, width=0.7, color=canvas.colors[0], zorder=3)
        for position, count in zip(x, data.counts, strict=True):
            bars.annotate(
                str(int(count)),
                (position, count),
                xytext=(0, 2),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize="x-small",
                color=theme_in_use.muted,
            )
        bars.set_ylabel(label("viz.label.mp_rows", canvas.lang))
        bars.tick_params(labelbottom=False)
        bars.set_ylim(0, 1.15 * float(np.max(data.counts)))
        rows = np.arange(k)
        grid_x, grid_y = np.meshgrid(x, rows)
        matrix.scatter(grid_x.ravel(), grid_y.ravel(), s=26, color=theme_in_use.grid, zorder=2)
        for column in range(m):
            hit = np.flatnonzero(data.patterns[column])
            matrix.scatter(np.full(hit.size, column), hit, s=34, color=theme_in_use.ink, zorder=4)
            if hit.size > 1:
                matrix.plot(
                    [column, column], [np.min(hit), np.max(hit)], color=theme_in_use.ink, zorder=3
                )
        matrix.set_yticks(rows, data.names)
        matrix.set_xticks([])
        matrix.set_xlim(-0.6, m - 0.4)
        matrix.set_ylim(k - 0.5, -0.5)  # the most often missing variable on top
        matrix.grid(False)
        marginal.barh(rows, data.n_missing, height=0.6, color=canvas.colors[1 % len(canvas.colors)])
        marginal.set_xlabel(label("viz.label.mp_missing", canvas.lang))
        marginal.tick_params(labelleft=False)
        marginal.grid(False)
        note = label(
            "viz.label.mp_note",
            canvas.lang,
            complete=data.n_complete,
            rows=data.n_rows,
            more=(
                label(
                    "viz.label.mp_more",
                    canvas.lang,
                    patterns=data.n_other_patterns,
                    n=data.n_other,
                )
                if data.n_other_patterns
                else ""
            )
            + never,
        )
        wrap_to_axes(
            side.text(
                0.0,
                1.0,
                note,
                ha="left",
                va="top",
                fontsize="small",
                color=theme_in_use.muted,
                transform=side.transAxes,
            ),
            side,
        )
        return fig


__all__ = ["missing_pattern"]
