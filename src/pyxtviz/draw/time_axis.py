"""The time axis: calendar positions turned into values, and ticks that are easy to read.

A figure draws against *calendar positions* (the ``time_index`` of the arrays), which are always
whole numbers one apart; :func:`time_values` turns them into what the axis shows (timestamps for a
dated panel, the integers of the time variable otherwise), and :func:`format_time_axis` chooses the
ticks (a few years for dates, whole numbers for integers).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Protocol

import numpy as np

if TYPE_CHECKING:
    import pandas as pd
    from matplotlib.axes import Axes

__all__ = ["CalendarLike", "format_time_axis", "time_axis_values", "time_step", "time_values"]


class CalendarLike(Protocol):
    """What these functions read of ``panel.calendar``."""

    @property
    def freq(self) -> Any:
        """Calendar unit, or ``None`` for plain integers."""
        ...

    def values(self, positions: Any) -> pd.Index:
        """Time values at the positions."""
        ...

    def datetimes(self, positions: Any) -> pd.DatetimeIndex:
        """Timestamps at the positions (dated calendars only)."""
        ...


def time_values(calendar: CalendarLike, positions: Sequence[int] | np.ndarray) -> np.ndarray:
    """Return the values to put on the time axis for some calendar positions.

    Parameters
    ----------
    calendar
        ``panel.calendar``.
    positions
        Calendar positions (``time_index`` values).

    Returns
    -------
    numpy.ndarray
        ``datetime64[ms]`` for a dated calendar, integers for a calendar of plain integers; an
        empty float array when there is no position.  Milliseconds, not nanoseconds: one value of a
        ``datetime64[ns]`` becomes a whole number outside numpy (plotly would write it as such).
    """
    positions = np.asarray(positions, dtype=np.int64)
    if positions.size == 0:
        return np.empty(0)
    stamps = calendar.datetimes if calendar.freq is not None else calendar.values
    values = np.asarray(stamps(positions).to_numpy())
    return values.astype("datetime64[ms]") if values.dtype.kind == "M" else values


def time_axis_values(calendar: CalendarLike, positions: Sequence[int] | np.ndarray) -> np.ndarray:
    """Return the positions as numbers matplotlib can draw and :func:`format_time_axis` can label.

    Dates become matplotlib's date numbers (days since 1970), whole numbers stay whole numbers (as
    floats).  ``np.asarray(time_values(...), dtype=float)`` is not the same: a ``datetime64`` cast
    to float gives nanoseconds, which matplotlib would read as days.

    Parameters
    ----------
    calendar
        ``panel.calendar``.
    positions
        Calendar positions (``time_index`` values).

    Returns
    -------
    numpy.ndarray
        ``float64``, one number per position.
    """
    values = time_values(calendar, positions)
    if values.dtype.kind == "M":
        from matplotlib.dates import date2num

        return np.asarray(date2num(values), dtype=float)
    return np.asarray(values, dtype=float)


def time_step(calendar: CalendarLike, positions: Sequence[int] | np.ndarray) -> float:
    """Return the usual distance between two consecutive periods on the time axis.

    Parameters
    ----------
    calendar
        ``panel.calendar``.
    positions
        Calendar positions to measure (at least two to get a step; otherwise 1).

    Returns
    -------
    float
        The median distance between consecutive positions, in the units of
        :func:`time_axis_values` (days for dates).
    """
    values = time_axis_values(calendar, np.unique(np.asarray(positions, dtype=np.int64)))
    return float(np.median(np.diff(values))) if values.size > 1 else 1.0


def format_time_axis(ax: Axes, calendar: CalendarLike, *, max_ticks: int | None = None) -> None:
    """Few, short ticks on the x axis: years or short dates for a dated panel, whole numbers else.

    Parameters
    ----------
    ax
        The axes whose x axis is a time axis (call it after drawing, so the span is known).
    calendar
        ``panel.calendar``.
    max_ticks
        Most ticks wanted; ``None`` leaves matplotlib's choice for whole numbers and uses 5 for
        dates.  A small panel of a grid asks for 3.
    """
    if calendar.freq is None:
        from matplotlib.ticker import MaxNLocator

        ax.xaxis.set_major_locator(
            MaxNLocator(integer=True) if max_ticks is None else MaxNLocator(max_ticks, integer=True)
        )
        return
    max_ticks = 5 if max_ticks is None else max_ticks
    from matplotlib.dates import AutoDateLocator, ConciseDateFormatter, DateFormatter, YearLocator

    low, high = ax.get_xlim()
    years = (high - low) / 365.25
    if years >= 1.5:
        ax.xaxis.set_major_locator(YearLocator(base=max(1, math.ceil(years / max_ticks))))
        ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    else:
        locator = AutoDateLocator(maxticks=max_ticks)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(ConciseDateFormatter(locator))
