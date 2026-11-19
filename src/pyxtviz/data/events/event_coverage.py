"""``pyxtviz.data.event_coverage``: which steps from the event are observed for the treated units.

For each step from the event (0 in the event period, negative before it), the number of treated
units that have a row there, and the share of all the treated units.  A unit is *observed* at a
step when the panel has a row for it in that period, whatever the values (as in ``units_timeline``).
The *common window* is the run of consecutive steps in which the share is at least ``required``
(every treated unit by default): the one that contains step 0 when step 0 qualifies, otherwise the
longest run (the earliest in case of a tie).  Over it, ``n_complete`` units are observed at every
step; with ``required=1`` that is every treated unit.  Units never treated have no step and are
only counted.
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
from pyxtviz.data._events import find_events
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["EventCoverageData", "event_coverage"]

register_messages(
    "viz",
    {
        "viz.option.ec_required": {
            "en": "required must be a number above 0 and at most 1 (the share of the treated "
            "units that must be observed), got {required!r}.",
            "fr": "required doit être un nombre supérieur à 0 et au plus 1 (la part des unités "
            "traitées qui doivent être observées), reçu {required!r}.",
        },
    },
)


@dataclass(frozen=True)
class EventCoverageData(Result):
    """What ``event_coverage`` draws.

    Attributes
    ----------
    event
        The indicator or the event period column that defined the events.
    required
        The share of the treated units that must be observed for a step to be in the window.
    steps
        Every step from the first to the last observed for some treated unit.
    count, share
        At each step, the treated units observed there and their share of all the treated units.
    window
        First and last step of the common window, or ``None`` when no step reaches ``required``.
    n_treated, n_never
        Units with an event, and units never treated.
    n_complete
        Treated units observed at every step of the window (0 when there is no window).
    """

    event: str
    required: float
    steps: IntArray
    count: IntArray
    share: FloatArray
    window: tuple[int, int] | None
    n_treated: int
    n_never: int
    n_complete: int

    def to_frame(self) -> pd.DataFrame:
        """Return the coverage at each step.

        Returns
        -------
        pandas.DataFrame
            One row per step (index ``step``): ``count`` and ``share``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"count": self.count, "share": self.share}, index=pd.Index(self.steps, name="step")
        )


def _common_window(steps: IntArray, ok: np.ndarray) -> tuple[int, int] | None:
    """Return the run of consecutive steps where ``ok``: the one through 0, else the longest."""
    if not ok.any():
        return None
    edges = np.diff(np.concatenate([[0], ok.astype(np.int8), [0]]))
    begin, finish = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1) - 1
    through = np.flatnonzero((steps[begin] <= 0) & (steps[finish] >= 0))
    pick = int(through[0]) if through.size else int(np.argmax(finish - begin))
    return int(steps[begin[pick]]), int(steps[finish[pick]])


def event_coverage(
    panel: ExtendedPanelLike,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    required: float = 1.0,
    lang: Lang | None = None,
) -> EventCoverageData:
    """Count the treated units observed at each step from their event.

    Parameters
    ----------
    panel
        The declared panel.
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (constant within the unit, missing if
        never treated).  Exactly one of ``indicator`` and ``event_period`` is given.
    required
        Share of the treated units that must be observed at a step for it to be in the common
        window, above 0 and at most 1 (default 1: every treated unit).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EventCoverageData
        The coverage of each step and the common window.

    Raises
    ------
    VizError
        If ``required`` is invalid or the event is not defined (see ``indicator`` and
        ``event_period``).
    """
    if not (
        isinstance(required, (int, float, np.integer, np.floating))
        and not isinstance(required, bool)
        and 0 < required <= 1
    ):
        key = "viz.option.ec_required"
        raise VizError(message(key, lang, required=required), key=key)
    arrays = panel.arrays([])
    events = find_events(panel, arrays, indicator=indicator, event_period=event_period, lang=lang)
    relative = events.relative(arrays)
    seen = np.isfinite(relative)
    step = relative[seen].astype(np.int64)
    first = int(np.min(step))
    steps = np.arange(first, int(np.max(step)) + 1, dtype=np.int64)
    count = np.bincount(step - first, minlength=steps.size).astype(np.int64)
    n_treated = events.n_treated
    share = count / n_treated
    window = _common_window(steps, share >= required - 1e-12)
    n_complete = 0
    if window is not None:
        inside = seen & (relative >= window[0]) & (relative <= window[1])
        rows = np.bincount(arrays.unit_of_row[inside], minlength=arrays.n_units)
        n_complete = int((rows == window[1] - window[0] + 1).sum())
    return EventCoverageData(
        event=events.name,
        required=float(required),
        steps=steps,
        count=count,
        share=share,
        window=window,
        n_treated=n_treated,
        n_never=int((~events.treated).sum()),
        n_complete=n_complete,
    )
