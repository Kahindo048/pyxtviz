"""The event of each unit, and the time of each row relative to it (shared by the events figures).

The same definitions as ``PanelData.event_time`` of ``pyxtpanel``: the event of a unit is the first
period in which a 0/1 *indicator* is non-zero, or the period given by an *event period* column
(constant within the unit, missing for a unit never treated).  The relative time of a row is its
distance to the event in steps of the calendar: 0 in the event period, negative before, positive
after; a unit with no event is *never treated* and has no relative time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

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
from pyxtviz.data._common import _as_calendar_values

if TYPE_CHECKING:
    from pyxtpanel.contract import PanelArrays

__all__ = ["NEVER", "Events", "find_events"]

#: The event position of a unit that is never treated.
NEVER = -1

register_messages(
    "viz",
    {
        "viz.option.event_one": {
            "en": "give exactly one of indicator= and event_period=.",
            "fr": "donnez exactement l'un de indicator= et event_period=.",
        },
        "viz.option.event_varies": {
            "en": "event_period {name!r} takes several values within the unit {unit!r}; it must "
            "be constant within a unit (missing for a unit never treated).",
            "fr": "event_period « {name} » prend plusieurs valeurs dans l'unité {unit!r} ; elle "
            "doit être constante dans l'unité (manquante si jamais traitée).",
        },
        "viz.option.event_none": {
            "en": "no unit has an event: {name!r} is never non-zero (or has no value), so there "
            "is nothing to draw.",
            "fr": "aucune unité n'a d'événement : « {name} » n'est jamais non nulle (ou n'a aucune "
            "valeur), il n'y a rien à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class Events:
    """The event of each unit.

    Attributes
    ----------
    name
        The indicator or the event period column that defined the events.
    event
        ``(n_units,)`` calendar position of the event of each unit, ``NEVER`` (``-1``) if it is
        never treated.
    """

    name: str
    event: IntArray

    @property
    def treated(self) -> np.ndarray:
        """``(n_units,)`` whether each unit has an event."""
        treated: np.ndarray = self.event != NEVER
        return treated

    @property
    def n_treated(self) -> int:
        """Units with an event."""
        return int(self.treated.sum())

    def relative(self, arrays: PanelArrays) -> FloatArray:
        """Return the time relative to the event of each row (``NaN`` for a never treated unit).

        Parameters
        ----------
        arrays
            The ``PanelArrays`` of the panel (row positions and units).

        Returns
        -------
        numpy.ndarray
            ``(n_obs,)`` steps from the event: 0 in the event period, negative before it.
        """
        event = self.event[arrays.unit_of_row]
        return np.where(event != NEVER, arrays.time_index - event, np.nan)


def find_events(
    panel: ExtendedPanelLike,
    arrays: PanelArrays,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    lang: Lang | None = None,
) -> Events:
    """Find the event of each unit from a 0/1 indicator or from a column of event periods.

    Parameters
    ----------
    panel
        The declared panel.
    arrays
        The ``PanelArrays`` of the figure, read from this panel without a restriction.
    indicator
        Name of a 0/1 variable; the event is the first period in which it is non-zero.
    event_period
        Name of a column that holds the period of the event (a value of the time variable,
        constant within the unit, missing if the unit is never treated).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    Events
        The event of each unit.

    Raises
    ------
    VizError
        If both or neither of ``indicator`` and ``event_period`` are given, ``event_period`` is not
        constant within a unit, or no unit has an event.
    """
    if (indicator is None) == (event_period is None):
        key = "viz.option.event_one"
        raise VizError(message(key, lang), key=key)
    n_units = arrays.n_units
    event = np.full(n_units, NEVER, dtype=np.int64)
    if indicator is not None:
        values = panel.arrays([indicator]).values[:, 0]
        on = (values != 0) & ~np.isnan(values)
        first = np.where(on, arrays.time_index, np.iinfo(np.int64).max)
        earliest = np.minimum.reduceat(first, arrays.offsets[:-1])
        event = np.where(earliest == np.iinfo(np.int64).max, NEVER, earliest).astype(np.int64)
        name = indicator
    else:
        assert event_period is not None
        import pandas as pd

        column = pd.Series(panel.sorted_column(event_period))
        given = column.notna().to_numpy()
        name = event_period
        if given.any():
            codes, uniques = pd.factorize(column[given])
            position_of = np.asarray(
                panel.calendar.positions_of(
                    _as_calendar_values(panel.calendar, uniques.tolist(), lang)
                ),
                dtype=np.int64,
            )
            per_row = np.full(arrays.n_obs, NEVER, dtype=np.int64)
            per_row[given] = position_of[codes]
            high = np.maximum.reduceat(per_row, arrays.offsets[:-1])
            seen = np.where(per_row == NEVER, np.iinfo(np.int64).max, per_row)
            low = np.minimum.reduceat(seen, arrays.offsets[:-1])
            varies = (high != NEVER) & (low != high)
            if varies.any():
                bad = int(np.flatnonzero(varies)[0])
                key = "viz.option.event_varies"
                raise VizError(message(key, lang, name=name, unit=arrays.unit_labels[bad]), key=key)
            event = high.astype(np.int64)
    if not (event != NEVER).any():
        key = "viz.option.event_none"
        raise VizError(message(key, lang, name=name), key=key)
    return Events(name=name, event=event)
