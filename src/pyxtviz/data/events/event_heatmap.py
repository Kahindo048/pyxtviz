"""``pyxtviz.data.event_heatmap``: every treated unit around its event, as a map.

One row per treated unit, one column per step from the event (0 in the event period, negative
before it), holding the variable, ``NaN`` where the unit is not observed.  The rows are put in the
order of the event (the earliest adopters first, then the order of the panel), of the mean of the
variable, or of the panel.  With ``rebase=True`` each unit is shifted by its own mean over the
periods before the event, so that the map shows the change from the level before the event; a unit
with no observation before the event cannot be shifted and is left out (counted in ``n_dropped``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._events import find_events
from pyxtviz.data._results import Result
from pyxtviz.data.events.event_window_lines import DEFAULT_WINDOW, check_window

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["EVENT_SORTS", "EventHeatmapData", "event_heatmap"]

#: The orders of the rows.
EVENT_SORTS: Final = ("event", "mean", "unit")

register_messages(
    "viz",
    {
        "viz.option.eh_sort": {
            "en": "sort must be 'event', 'mean' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'event', 'mean' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.eh_rebase": {
            "en": "rebase=True needs periods before the event: the window must start before 0, "
            "got {window!r}.",
            "fr": "rebase=True a besoin de périodes avant l'événement : la fenêtre doit "
            "commencer avant 0, reçu {window!r}.",
        },
        "viz.option.eh_empty": {
            "en": "no treated unit is observed in the window {window!r}, so there is nothing to "
            "draw.",
            "fr": "aucune unité traitée n'est observée dans la fenêtre {window!r}, il n'y a "
            "rien à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class EventHeatmapData(Result):
    """What ``event_heatmap`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    event
        The indicator or the event period column that defined the events.
    rebase
        Whether each unit was shifted by its mean before the event.
    sort
        The order of the rows: ``"event"``, ``"mean"`` or ``"unit"``.
    grid
        ``(n_units, n_steps)`` values, ``NaN`` where the unit is not observed; rows in the order
        drawn (top to bottom).
    steps
        Step from the event of each column.
    labels
        Identifier of the unit of each row.
    event_position
        Calendar position of the event of each row.
    n_never, n_dropped
        Units never treated (not drawn), and treated units left out of a rebased map for want of
        an observation before the event.
    """

    variable: str
    automatic: bool
    event: str
    rebase: bool
    sort: str
    grid: FloatArray
    steps: IntArray
    labels: np.ndarray
    event_position: IntArray
    n_never: int
    n_dropped: int

    @property
    def n_units(self) -> int:
        """Treated units drawn."""
        return int(self.grid.shape[0])

    def to_frame(self) -> pd.DataFrame:
        """Return the map as a table.

        Returns
        -------
        pandas.DataFrame
            One row per unit (in the order drawn), one column per step from the event.
        """
        import pandas as pd

        return pd.DataFrame(self.grid, index=pd.Index(self.labels, name="unit"), columns=self.steps)


def event_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
    sort: str = "event",
    lang: Lang | None = None,
) -> EventHeatmapData:
    """Compute the matrix of a variable over the treated units and the steps from the event.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (constant within the unit, missing if
        never treated).  Exactly one of ``indicator`` and ``event_period`` is given.
    window
        ``(start, end)`` in steps from the event, ``start <= 0 <= end`` (default ``(-5, 5)``);
        either end ``None`` for as far as the data go, or ``None`` for the whole span.
    rebase
        Shift each unit by its mean over the periods before the event.
    sort
        ``"event"`` (default: the earliest event first), ``"mean"`` (the highest mean first) or
        ``"unit"`` (the order of the panel).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EventHeatmapData
        The matrix and the order of the units.

    Raises
    ------
    VizError
        If ``sort`` or ``window`` is invalid, ``rebase`` has no period before the event to use,
        the event is not defined, or no treated unit is observed in the window.
    DataError
        If a column is not in the panel or is not numeric.
    """
    if sort not in EVENT_SORTS:
        key = "viz.option.eh_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    low, high = check_window(window, lang)
    if rebase and low == 0:
        key = "viz.option.eh_rebase"
        raise VizError(message(key, lang, window=window), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    events = find_events(panel, arrays, indicator=indicator, event_period=event_period, lang=lang)
    relative = events.relative(arrays)
    inside = np.isfinite(relative)
    if low is not None:
        inside &= relative >= low
    if high is not None:
        inside &= relative <= high
    y = arrays.values[:, 0].copy()
    unit_of_row = arrays.unit_of_row
    n_units = arrays.n_units
    observed = inside & np.isfinite(y)
    asked = np.bincount(unit_of_row[observed], minlength=n_units)
    n_dropped = 0
    if rebase:
        before = observed & (relative < 0)
        total = np.bincount(unit_of_row[before], weights=y[before], minlength=n_units)
        number = np.bincount(unit_of_row[before], minlength=n_units)
        base = np.where(number > 0, total / np.maximum(number, 1), np.nan)
        y = y - base[unit_of_row]
        n_dropped = int(((asked > 0) & (number == 0)).sum())
    value = inside & np.isfinite(y)
    if not value.any():
        key = "viz.option.eh_empty"
        raise VizError(message(key, lang, window=window), key=key)
    first = int(np.min(relative[value]))
    last = int(np.max(relative[value]))
    steps = np.arange(first, last + 1, dtype=np.int64)
    has_value = np.bincount(unit_of_row[value], minlength=n_units) > 0
    rows = np.flatnonzero(has_value)
    row_of_unit = np.full(n_units, -1, dtype=np.int64)
    row_of_unit[rows] = np.arange(rows.size)
    grid = np.full((rows.size, steps.size), np.nan)
    grid[row_of_unit[unit_of_row[value]], (relative[value] - first).astype(np.int64)] = y[value]
    if sort == "event":
        order = np.lexsort((np.arange(rows.size), events.event[rows]))
    elif sort == "mean":
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = np.nanmean(grid, axis=1)
        order = np.argsort(-mean, kind="stable")
    else:
        order = np.arange(rows.size)
    return EventHeatmapData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        event=events.name,
        rebase=rebase,
        sort=sort,
        grid=grid[order],
        steps=steps,
        labels=arrays.unit_labels[rows][order],
        event_position=events.event[rows][order].astype(np.int64),
        n_never=int((~events.treated).sum()),
        n_dropped=n_dropped,
    )
