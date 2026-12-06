"""``instrument_count``: the instruments of a dynamic-panel estimator against the units.

The number of instruments a dynamic-panel GMM estimator (Arellano-Bond) would use, for each limit
on the number of lags used as instruments, counted without estimating anything: one column per
period and lag (the line that climbs) and, collapsed, one column per lag (the flat one), against
the number of units (the dashed line).  An instrument count above the number of units is a common
sign of proliferation, which weakens the Hansen test of the over-identifying restrictions.  The
equations are those ``usable_equations`` of ``pyxtpanel`` finds on the panel, holes included.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.ticker import MaxNLocator
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.diagnostics.instrument_count import instrument_count as compute
from pyxtviz.draw.labels import end_labels
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.ic_xlabel": {
            "en": "Oldest lag used as an instrument",
            "fr": "Retard le plus ancien utilisé comme instrument",
        },
        "viz.label.ic_ylabel": {"en": "Instruments", "fr": "Instruments"},
        "viz.label.ic_uncollapsed": {"en": "uncollapsed", "fr": "non réduits"},
        "viz.label.ic_collapsed": {"en": "collapsed", "fr": "réduits"},
        "viz.label.ic_units": {"en": "{n} units", "fr": "{n} unités"},
        "viz.label.ic_title": {
            "en": "Instruments of {name} ({lags} lag(s), {transform}): {u} against {n} units "
            "with all the lags",
            "fr": "Instruments de {name} ({lags} retard(s), {transform}) : {u} contre {n} unités "
            "avec tous les retards",
        },
        "viz.label.ic_note": {
            "en": "the count passes the number of units from the lag {m}",
            "fr": "le nombre dépasse celui des unités à partir du retard {m}",
        },
    },
)

SPEC = VizSpec(
    family="diagnostics",
    level="axes",
    question={
        "en": "Are there too many instruments for the number of units (proliferation)?",
        "fr": "Y a-t-il trop d'instruments par rapport aux unités (prolifération) ?",
    },
    summary="The instruments of a dynamic-panel GMM by lag limit, collapsed or not, against N.",
    wave=3,
    gallery=(
        GalleryExample(
            "instrument_count",
            "The instruments of a dynamic model of growth with one lag, for each oldest lag used: "
            "one column per period and lag (climbing) or collapsed, against the number of "
            "countries.",
            ("growth",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("usable_equations", "hansen"),
)


@register_kind("instrument_count", SPEC)
def instrument_count(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    transform: str = "fd",
    exog: Sequence[str] = (),
    max_lag: int | None = None,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw the number of instruments of a dynamic-panel estimator against the number of units.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        The dependent variable (a column); when omitted, the first numeric variable that changes
        over time.
    lags
        Lags of the variable among the regressors, from 0 to 10 (default 1).
    transform
        ``"fd"`` (first differences, default) or ``"fod"`` (forward orthogonal deviations).
    exog
        Other regressors that must exist after the transformation; each adds one instrument.
    max_lag
        The largest limit on the lags counted (default: as far as the calendar allows).
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``; its first two colours are the two
        counts.
    title
        ``None`` for the figure's own title, a text, or ``""`` for none.
    legend
        Accepted for uniformity; the lines are named at their end.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the lines are drawn on.

    Raises
    ------
    VizError
        If ``transform``, ``lags`` or ``max_lag`` is invalid, or no equation is usable.
    """
    import matplotlib

    with open_canvas(
        "instrument_count",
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
            lags=lags,
            transform=transform,
            exog=exog,
            max_lag=max_lag,
            lang=canvas.lang,
        )
        theme_in_use = canvas.theme
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, theme_in_use.panel_height
            )
        base = matplotlib.rcParams["lines.linewidth"]
        x = data.limits.astype(float)
        first, second = canvas.colors[0], canvas.colors[1 % len(canvas.colors)]
        n = float(data.n_units_usable)
        axes.axhline(n, color=theme_in_use.ink, linewidth=1.0, linestyle="--", zorder=2)
        axes.plot(x, data.uncollapsed, color=first, linewidth=1.5 * base, marker="o", markersize=4)
        axes.plot(
            x,
            data.collapsed,
            color=second,
            linewidth=1.5 * base,
            marker="s",
            markersize=4,
            linestyle="--",
        )
        axes.set_ylim(bottom=0, top=max(float(np.max(data.uncollapsed)), n) * 1.12)
        axes.xaxis.set_major_locator(MaxNLocator(integer=True))
        axes.margins(x=0.16)
        axes.set_xlabel(label("viz.label.ic_xlabel", canvas.lang))
        axes.set_ylabel(label("viz.label.ic_ylabel", canvas.lang))
        axes.annotate(
            label("viz.label.ic_units", canvas.lang, n=data.n_units_usable),
            xy=(0.0, n),
            xycoords=("axes fraction", "data"),
            xytext=(4, 3),
            textcoords="offset points",
            va="bottom",
            fontsize="small",
            color=theme_in_use.muted,
        )
        end_labels(
            axes,
            x,
            [data.uncollapsed.astype(float), data.collapsed.astype(float)],
            [
                label("viz.label.ic_uncollapsed", canvas.lang),
                label("viz.label.ic_collapsed", canvas.lang),
            ],
            [first, second],
        )
        above = data.first_limit_above_units
        headline = label(
            "viz.label.ic_title",
            canvas.lang,
            name=data.variable,
            lags=data.lags,
            transform=data.transform,
            u=int(data.uncollapsed[-1]),
            n=data.n_units_usable,
        )
        note = label("viz.label.ic_note", canvas.lang, m=above) if above is not None else ""
        canvas.default_title = "\n".join([headline, note]) if note else headline
        return axes


__all__ = ["instrument_count"]
