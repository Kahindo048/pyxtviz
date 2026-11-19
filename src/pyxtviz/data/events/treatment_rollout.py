"""``pyxtviz.data.treatment_rollout``: in which order the units are treated, period by period.

A matrix of one row per unit and one column per period holding the state of a 0/1 *indicator*:
``1`` where it is non-zero (treated), ``0`` where it is zero, ``NaN`` where the unit is not
observed or the value is missing.  The event of a unit is the first period in which the indicator
is non-zero (the definition of ``PanelData.event_time``); the rows are put in the order of the
event (the earliest first, the units never treated last) or in the order of the panel.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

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
from pyxtviz.data._common import TimeWindow, resolve_time, resolve_variables
from pyxtviz.data._events import NEVER, find_events
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["SORTS", "TreatmentRolloutData", "check_sort", "treatment_rollout"]

#: The orders of the rows.
SORTS: Final = ("event", "unit")

register_messages(
    "viz",
    {
        "viz.option.tr_sort": {
            "en": "sort must be 'event' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'event' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.tr_indicator": {
            "en": "give indicator=, the name of the 0/1 column that switches the treatment on.",
            "fr": "donnez indicator=, le nom de la colonne 0/1 qui indique le traitement.",
        },
    },
)


@dataclass(frozen=True)
class TreatmentRolloutData(Result):
    """What ``treatment_rollout`` draws.

    Attributes
    ----------
    indicator
        Name of the indicator.
    grid
        ``(n_units, n_periods)``: ``1.0`` treated, ``0.0`` not treated, ``NaN`` not observed or
        missing; rows in the order drawn (top to bottom).
    positions
        Calendar position of each column.
    labels
        Identifier of the unit of each row.
    event
        ``(n_units,)`` calendar position of the event of each row's unit (``NEVER``, ``-1``, if it
        is never treated), whether or not it is inside the window.
    window
        The part of the calendar drawn.
    """

    indicator: str
    grid: FloatArray
    positions: IntArray
    labels: np.ndarray
    event: IntArray
    window: TimeWindow

    @property
    def n_units(self) -> int:
        """Units drawn (those with a row in the window)."""
        return int(self.grid.shape[0])

    @property
    def n_treated(self) -> int:
        """Units drawn that have an event."""
        return int((self.event != NEVER).sum())

    @property
    def n_never(self) -> int:
        """Units drawn that are never treated."""
        return self.n_units - self.n_treated

    @property
    def cohorts(self) -> IntArray:
        """The distinct event positions among the units drawn, in increasing order."""
        found = self.event[self.event != NEVER]
        return np.unique(found).astype(np.int64)

    @property
    def share_treated(self) -> float:
        """Share of the observed cells that are treated."""
        seen = np.isfinite(self.grid)
        return float(np.nansum(self.grid) / seen.sum()) if seen.any() else float("nan")

    def to_frame(self) -> pd.DataFrame:
        """Return the matrix as a table.

        Returns
        -------
        pandas.DataFrame
            One row per unit (in the order drawn), one column per calendar position.
        """
        import pandas as pd

        return pd.DataFrame(
            self.grid, index=pd.Index(self.labels, name="unit"), columns=self.positions
        )


def check_sort(sort: Any, lang: Lang | None) -> Literal["event", "unit"]:
    """Check the argument ``sort`` and return it.

    Parameters
    ----------
    sort
        Should be ``"event"`` or ``"unit"``.
    lang
        Language of the error.

    Returns
    -------
    str
        The order of the rows.

    Raises
    ------
    VizError
        If ``sort`` is neither.
    """
    if sort == "event":
        return "event"
    if sort == "unit":
        return "unit"
    raise VizError(message("viz.option.tr_sort", lang, sort=sort), key="viz.option.tr_sort")


def treatment_rollout(
    panel: ExtendedPanelLike,
    indicator: str | None = None,
    *,
    sort: Literal["event", "unit"] = "event",
    time: Any = None,
    lang: Lang | None = None,
) -> TreatmentRolloutData:
    """Compute the state of the treatment of each unit in each period.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of a 0/1 column (a column, not a Stata term).
    sort
        ``"event"`` (default: the earliest event first, the units never treated last, ties in the
        order of the panel) or ``"unit"`` (the order of the panel).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
        The events are always those of the whole panel.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TreatmentRolloutData
        The matrix, the order of the units and the event of each.

    Raises
    ------
    VizError
        If ``indicator`` is missing, ``sort`` is invalid, no unit has an event, or the time window
        holds no observation.
    DataError
        If the indicator is not in the panel or is not numeric.
    """
    order = check_sort(sort, lang)
    if indicator is None:
        key = "viz.option.tr_indicator"
        raise VizError(message(key, lang), key=key)
    found = resolve_variables(panel, variable=indicator, lang=lang)
    arrays = found.arrays
    events = find_events(panel, arrays, indicator=indicator, lang=lang)
    window = resolve_time(panel, arrays, time, lang=lang)
    period = arrays.time_index[window.mask]
    unit = arrays.unit_of_row[window.mask]
    low = int(np.min(period))
    width = int(np.max(period)) - low + 1
    state = np.where(np.isnan(arrays.values[:, 0]), np.nan, arrays.values[:, 0] != 0)
    full = np.full((arrays.n_units, width), np.nan)
    full[unit, period - low] = state[window.mask]
    present = np.zeros(arrays.n_units, dtype=bool)
    present[unit] = True  # the units that have a row in the window
    rows = np.flatnonzero(present)
    if order == "event":
        key_of = np.where(events.event[rows] == NEVER, np.iinfo(np.int64).max, events.event[rows])
        rows = rows[np.argsort(key_of, kind="stable")]
    return TreatmentRolloutData(
        indicator=found.names("variable")[0],
        grid=full[rows],
        positions=np.arange(low, low + width, dtype=np.int64),
        labels=arrays.unit_labels[rows],
        event=events.event[rows],
        window=window,
    )
