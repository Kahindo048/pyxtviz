"""``pyxtviz.data.event_window_lines``: a variable around the event, unit by unit and on average.

The time of each row is its distance to the event of its unit in steps of the calendar (0 in the
event period, negative before it), as in ``PanelData.event_time``.  The result holds the line of
each treated unit drawn (all of them up to ``DEFAULT_SAMPLE``, a reproducible sample beyond) and,
at each distance to the event, the mean of the variable over *all* the treated units observed
there, with how many they are.  A unit that is never treated has no event and no line.

With ``rebase=True`` each unit is shifted by its own mean over the periods before the event (the
periods of the window with a negative time), so that the lines start around 0 and the mean shows
the change from the level before the event; a unit with no observation before the event cannot be
shifted and is left out (counted in ``n_dropped``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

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
from pyxtviz.data._common import UnitSelection, resolve_variables, select_units
from pyxtviz.data._events import find_events
from pyxtviz.data._results import Result
from pyxtviz.data.dynamics.lines import UnitLine

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "DEFAULT_SAMPLE",
    "DEFAULT_WINDOW",
    "EventWindowLinesData",
    "check_window",
    "event_window_lines",
]

#: Units drawn when more are treated and the call does not say (every unit up to this many).
DEFAULT_SAMPLE: Final = 200

#: The default window, in steps from the event.
DEFAULT_WINDOW: Final = (-5, 5)

register_messages(
    "viz",
    {
        "viz.option.ew_window": {
            "en": "window must be a pair (start, end) of whole numbers with start <= 0 <= end "
            "(None for an open end), got {window!r}.",
            "fr": "window doit être une paire (début, fin) d'entiers avec début <= 0 <= fin "
            "(None pour une borne ouverte), reçu {window!r}.",
        },
        "viz.option.ew_rebase": {
            "en": "rebase=True needs periods before the event: the window must start before 0, "
            "got {window!r}.",
            "fr": "rebase=True a besoin de périodes avant l'événement : la fenêtre doit "
            "commencer avant 0, reçu {window!r}.",
        },
        "viz.option.ew_empty": {
            "en": "no treated unit is observed in the window {window!r}, so there is nothing to "
            "draw.",
            "fr": "aucune unité traitée n'est observée dans la fenêtre {window!r}, il n'y a "
            "rien à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class EventWindowLinesData(Result):
    """What ``event_window_lines`` draws.

    Attributes
    ----------
    variable
        Name of the variable drawn (canonical, ``"D.gdp"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    event
        The indicator or the event period column that defined the events.
    rebase
        Whether each unit was shifted by its mean before the event.
    selection
        The units chosen to be drawn and how (sample, seed, highlighted units).
    lines
        One :class:`pyxtviz.data.dynamics.lines.UnitLine` per treated unit drawn, in unit order;
        its ``positions`` are steps from the event, not calendar positions.
    steps
        Every step from the first to the last of the window (contiguous whole numbers).
    mean, count
        At each step, the mean of the variable over the treated units observed there, and how
        many they are (``NaN`` and ``0`` where none is).
    n_treated
        Treated units with at least one value in the window: those the mean is made of.
    n_never
        Units never treated (no event, not drawn).
    n_dropped
        Treated units left out of a rebased figure for want of an observation before the event.
    window
        First and last step of the window actually covered by the data.
    """

    variable: str
    automatic: bool
    event: str
    rebase: bool
    selection: UnitSelection
    lines: tuple[UnitLine, ...]
    steps: IntArray
    mean: FloatArray
    count: IntArray
    n_treated: int
    n_never: int
    n_dropped: int
    window: tuple[int, int]

    def to_frame(self) -> pd.DataFrame:
        """Return the mean at each step from the event.

        Returns
        -------
        pandas.DataFrame
            One row per step (index ``step``): ``mean`` and ``count``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"mean": self.mean, "count": self.count}, index=pd.Index(self.steps, name="step")
        )


def check_window(window: Any, lang: Lang | None) -> tuple[int | None, int | None]:
    """Return the two ends of the window (``None`` for an open end) or raise."""
    key = "viz.option.ew_window"
    if window is None:
        return None, None
    ok = isinstance(window, (tuple, list)) and len(window) == 2
    if ok:
        for end in window:
            ok = ok and (
                end is None or isinstance(end, (int, np.integer)) and not isinstance(end, bool)
            )
    if not ok:
        raise VizError(message(key, lang, window=window), key=key)
    low, high = window
    if (low is not None and low > 0) or (high is not None and high < 0):
        raise VizError(message(key, lang, window=window), key=key)
    return (None if low is None else int(low)), (None if high is None else int(high))


def event_window_lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    rebase: bool = False,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    lang: Lang | None = None,
) -> EventWindowLinesData:
    """Compute the variable around the event of each treated unit, and its mean.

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
    units, sample, seed, highlight
        The treated units to draw (see :func:`pyxtviz.data._common.select_units`); by default
        every treated unit, or a reproducible sample of :data:`DEFAULT_SAMPLE` when more.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EventWindowLinesData
        The lines, and the mean at each step.

    Raises
    ------
    VizError
        If ``window`` is invalid, ``rebase`` has no period before the event to use, the event is
        not defined (see ``indicator`` and ``event_period``), no treated unit is observed in the
        window, or another option is invalid.
    DataError
        If a column is not in the panel or is not numeric.
    """
    low, high = check_window(window, lang)
    if rebase and low == 0:
        key = "viz.option.ew_rebase"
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
    if not inside.any():
        key = "viz.option.ew_empty"
        raise VizError(message(key, lang, window=window), key=key)
    y = arrays.values[:, 0].copy()
    unit_of_row = arrays.unit_of_row
    n_units = arrays.n_units
    seen_before = np.zeros(n_units, dtype=bool)
    if rebase:
        before = inside & (relative < 0) & np.isfinite(y)
        total = np.bincount(unit_of_row[before], weights=y[before], minlength=n_units)
        number = np.bincount(unit_of_row[before], minlength=n_units)
        seen_before = number > 0
        base = np.where(seen_before, total / np.maximum(number, 1), np.nan)
        y = y - base[unit_of_row]
    value = inside & np.isfinite(y)
    has_value = np.bincount(unit_of_row[value], minlength=n_units) > 0
    n_dropped = 0
    if rebase:
        asked = np.bincount(
            unit_of_row[inside & np.isfinite(arrays.values[:, 0])], minlength=n_units
        )
        n_dropped = int(((asked > 0) & ~seen_before).sum())
    if not value.any():
        key = "viz.option.ew_empty"
        raise VizError(message(key, lang, window=window), key=key)
    first = int(np.min(relative[inside]))
    last = int(np.max(relative[inside]))
    steps = np.arange(first, last + 1, dtype=np.int64)
    slot = (relative[value] - first).astype(np.int64)
    count = np.bincount(slot, minlength=steps.size).astype(np.int64)
    total_by_step = np.bincount(slot, weights=y[value], minlength=steps.size)
    mean = np.where(count > 0, total_by_step / np.maximum(count, 1), np.nan)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(inside, y, np.nan),
        eligible=has_value,
        lang=lang,
    )
    drawn: list[UnitLine] = []
    for code in selection.codes.tolist():
        rows = slice(int(arrays.offsets[code]), int(arrays.offsets[code + 1]))
        keep = inside[rows]
        if keep.any():  # a unit never treated, named in units=, has nothing to draw
            drawn.append(
                UnitLine(
                    label=arrays.unit_labels[code],
                    code=int(code),
                    positions=relative[rows][keep].astype(np.int64),
                    values=y[rows][keep],
                )
            )
    return EventWindowLinesData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        event=events.name,
        rebase=rebase,
        selection=selection,
        lines=tuple(drawn),
        steps=steps,
        mean=mean,
        count=count,
        n_treated=int(has_value.sum()),
        n_never=int((~events.treated).sum()),
        n_dropped=n_dropped,
        window=(first, last),
    )
