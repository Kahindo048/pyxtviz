"""``states``: units by periods coloured by state, like R's ``panelView``.

Moved from ``pyxtpanel`` (its ``plot(kind="states")``): same name, same arguments, same look under
the theme ``paper``.  One panel, so the figure is of level ``"axes"``: it returns the ``Axes`` and
draws on yours when you give ``ax=``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data.structure.states import ABSENT, MISSING
from pyxtviz.data.structure.states import states as compute
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import label

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

register_messages(
    "viz",
    {
        "viz.label.states_units": {"en": "Units", "fr": "Unités"},
        "viz.label.states_missing": {"en": "value missing", "fr": "valeur manquante"},
        "viz.label.states_absent": {"en": "not observed", "fr": "non observée"},
        "viz.label.states_changing": {
            "en": "{n} of {units} units change state",
            "fr": "{n} unités sur {units} changent d'état",
        },
    },
)

#: The first state is a neutral colour (the usual "untreated"); the others follow the palette.
NEUTRAL = "#cdd5df"

SPEC = VizSpec(
    family="structure",
    level="axes",
    question={
        "en": "In which state (a discrete variable) is each unit in each period?",
        "fr": "Dans quel état (variable discrète) est chaque unité à chaque période ?",
    },
    summary="Map of units by periods coloured by the state of a discrete variable "
    "(treatment status), missing cells distinct.",
    wave=0,
    gallery=(
        GalleryExample(
            "states",
            "The state of the reform for each country and year, the earliest adopters first.",
            ("reform",),
            {},
        ),
    ),
    options=("variables", "style"),
    relies_on=("variation", "spells"),
)


@register_kind("states", SPEC)
def states(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["first_change", "unit"] = "first_change",
    max_states: int = 8,
    ax: Axes | None = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> Axes:
    """Draw one cell per (unit, period) coloured by the state of ``variable``.

    Cells where the unit has no row are in the colour of the page and cells where the value is
    missing are light grey, so that a missing treatment status is never mistaken for an untreated
    unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete numeric variable (a 0/1 treatment, a regime...); when omitted, the first
        numeric variable that changes over time.
    sort
        ``"first_change"`` (default) puts the units that change state earliest at the top, which
        shows the timing of a staggered treatment; ``"unit"`` keeps the order of the units.
    max_states
        Refuse a variable with more distinct values.
    ax
        Axes to draw on instead of a new figure.
    figsize
        ``(width, height)`` in inches of the new figure (not with ``ax``).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for the figure's own title (the variable and the units that change state), a
        text, or ``""`` for none.
    legend
        ``False`` removes the legend of the states.

    Returns
    -------
    matplotlib.axes.Axes
        The axes the map is drawn on.

    Raises
    ------
    VizError
        If ``sort`` or ``max_states`` is invalid, or the variable has more than ``max_states``
        distinct values.
    """
    import numpy as np
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    with open_canvas(
        "states",
        level="axes",
        ax=ax,
        figsize=figsize,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, sort=sort, max_states=max_states, lang=canvas.lang)
        theme_in_use, calendar = canvas.theme, panel.calendar
        assert canvas.ax is not None
        axes = canvas.ax
        if ax is None and figsize is None:
            cast("Figure", canvas.fig).set_size_inches(
                theme_in_use.width, 1.1875 * theme_in_use.panel_height
            )
        k = data.states.size
        absent_colour, missing_colour = theme_in_use.background, theme_in_use.grid
        state_colours = [NEUTRAL, *(canvas.colors[i % len(canvas.colors)] for i in range(k))][:k]
        axes.imshow(
            data.grid + 2,
            aspect="auto",
            interpolation="nearest",
            cmap=ListedColormap([absent_colour, missing_colour, *state_colours]),
            vmin=0,
            vmax=k + 1,
        )
        ticks = np.arange(0, data.positions.size, max(1, -(-data.positions.size // 8)))
        axes.set_xticks(ticks, calendar.labels(data.positions[ticks]))
        axes.grid(False)
        axes.set_xlabel(panel.time_name)
        axes.set_ylabel(label("viz.label.states_units", canvas.lang))
        n_units = data.grid.shape[0]
        if n_units <= 40:  # name the rows when they fit, otherwise leave them unlabelled
            axes.set_yticks(range(n_units), [str(unit) for unit in data.labels], fontsize="x-small")
        else:
            axes.set_yticks([])
        handles = [
            Patch(facecolor=state_colours[i], edgecolor="none", label=f"{data.states[i]:g}")
            for i in range(k)
        ]
        if (data.grid == MISSING).any():
            handles.append(
                Patch(
                    facecolor=missing_colour,
                    edgecolor=theme_in_use.muted,
                    label=label("viz.label.states_missing", canvas.lang),
                )
            )
        if (data.grid == ABSENT).any():
            handles.append(
                Patch(
                    facecolor=absent_colour,
                    edgecolor=theme_in_use.muted,
                    label=label("viz.label.states_absent", canvas.lang),
                )
            )
        axes.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.16),
            ncol=max(1, len(handles)),
            fontsize="small",
            frameon=False,
        )
        canvas.default_title = f"{data.variable}: " + label(
            "viz.label.states_changing", canvas.lang, n=data.n_changing, units=n_units
        )
        return axes


__all__ = ["states"]
