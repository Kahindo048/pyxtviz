"""``pyxtviz.data.cohort_means``: the mean trajectory of each cohort of adoption.

A *cohort* is the set of units whose event happens in the same period (see
:mod:`pyxtviz.data._events`).  For each cohort, in each calendar period, the mean of the variable
over the units of the cohort observed in it; units never treated form one more group, the
*controls*.  At most ``MAX_COHORTS`` cohorts are told apart (the most populous ones, in the order of
their event); the others are gathered in one group, "other cohorts".  Cohorts are compared in
calendar time, so that a common shock shows as parallel movements and a treatment effect as a
departure after the event.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._events import NEVER, find_events
from pyxtviz.data._grids import period_positions
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_COHORTS", "CohortMeansData", "cohort_means"]

#: Cohorts told apart (the most populous); the others are gathered in one group.
MAX_COHORTS: Final = 7


@dataclass(frozen=True)
class CohortMeansData(Result):
    """What ``cohort_means`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    event
        The indicator or the event period column that defined the events.
    positions
        Calendar position of each period of the window.
    cohort_event
        Calendar position of the event of each cohort drawn, in order; ``-1`` for the group that
        gathers the other cohorts.
    size
        Units of each cohort.
    mean, count
        ``(n_cohorts, n_periods)`` mean of the variable and units observed, for each cohort.
    control_mean, control_count
        The same for the units never treated.
    n_never, n_cohorts_total
        Units never treated, and cohorts of the panel (before gathering).
    """

    variable: str
    automatic: bool
    event: str
    positions: IntArray
    cohort_event: IntArray
    size: IntArray
    mean: FloatArray
    count: IntArray
    control_mean: FloatArray
    control_count: IntArray
    n_never: int
    n_cohorts_total: int

    @property
    def has_controls(self) -> bool:
        """Whether some unit is never treated."""
        return self.n_never > 0

    def to_frame(self) -> pd.DataFrame:
        """Return the mean of each cohort in each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``), one column per cohort (named by the position
            of its event, ``"other"`` and ``"never"``).
        """
        import pandas as pd

        names = ["other" if e == NEVER else str(int(e)) for e in self.cohort_event]
        columns = {name: self.mean[i] for i, name in enumerate(names)}
        if self.has_controls:
            columns["never"] = self.control_mean
        return pd.DataFrame(columns, index=pd.Index(self.positions, name="position"))


def cohort_means(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    time: Any = None,
    lang: Lang | None = None,
) -> CohortMeansData:
    """Compute the mean of a variable in each cohort of adoption, period by period.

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
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CohortMeansData
        The mean trajectory of each cohort and of the controls.

    Raises
    ------
    VizError
        If the event is not defined (see ``indicator`` and ``event_period``) or no unit has one.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    events = find_events(panel, arrays, indicator=indicator, event_period=event_period, lang=lang)
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    positions = period_positions(arrays.time_index, window.mask)
    counts = np.bincount(events.event[events.treated])
    when = np.flatnonzero(counts)
    order = when[np.argsort(-counts[when], kind="stable")][:MAX_COHORTS]
    kept = np.sort(order)  # in the order of the event
    slot_of_event = np.full(counts.size, -1, dtype=np.int64)
    slot_of_event[kept] = np.arange(kept.size)
    pooled = int(when.size - kept.size)
    n_groups = kept.size + (1 if pooled else 0)
    unit_slot = np.full(arrays.n_units, -1, dtype=np.int64)
    treated = events.treated
    unit_slot[treated] = slot_of_event[events.event[treated]]
    if pooled:
        unit_slot[treated & (unit_slot < 0)] = kept.size
    row_slot = unit_slot[arrays.unit_of_row]
    valid = window.mask & np.isfinite(y)
    column = arrays.time_index - int(positions[0])

    def means(rows: np.ndarray, groups: int, slots: np.ndarray) -> tuple[FloatArray, IntArray]:
        total = np.zeros((groups, positions.size))
        number = np.zeros((groups, positions.size), dtype=np.int64)
        np.add.at(total, (slots[rows], column[rows]), y[rows])
        np.add.at(number, (slots[rows], column[rows]), 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(number > 0, total / np.maximum(number, 1), np.nan), number

    cohort_rows = np.flatnonzero(valid & (row_slot >= 0))
    mean, count = means(cohort_rows, n_groups, row_slot)
    never_rows = np.flatnonzero(valid & ~treated[arrays.unit_of_row])
    zero = np.zeros(arrays.n_obs, dtype=np.int64)
    control_mean, control_count = means(never_rows, 1, zero)
    size = np.bincount(unit_slot[unit_slot >= 0], minlength=n_groups).astype(np.int64)
    return CohortMeansData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        event=events.name,
        positions=positions,
        cohort_event=np.concatenate([kept, [NEVER]] if pooled else [kept]).astype(np.int64),
        size=size,
        mean=mean,
        count=count,
        control_mean=control_mean[0],
        control_count=control_count[0],
        n_never=int((~treated).sum()),
        n_cohorts_total=int(when.size),
    )
