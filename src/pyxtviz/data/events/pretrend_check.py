"""``pyxtviz.data.pretrend_check``: treated and control units before the event, compared.

A descriptive comparison, not a test.  For each cohort (the units whose event falls in the same
period) the treated units are followed from ``start`` periods before the event to ``end`` periods
after it; the *controls* of the cohort are the units not yet treated on the dates of that window
(their event is later, or they are never treated), followed over the same calendar dates, so that a
shock common to all units hits both groups.  Each unit is shifted by its own mean over the periods
before the event (the steps from ``start`` to -1), so that only the movement is compared and not
the level.  The cohorts are then pooled: at each step, the mean over all the (unit, cohort) pairs
observed there.  A control unit may serve several cohorts.  A cohort with no control is left out
(counted in ``n_skipped``), and so are the units with no observation before the event
(``n_dropped``).

The gap is the treated mean minus the control mean at each step; ``slope`` is the least-squares
slope of the gap over the steps before the event (``NaN`` with fewer than two), a number to read
beside the picture: the gap of two groups moving alike before the event is flat around 0.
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
from pyxtviz.data._events import NEVER, find_events
from pyxtviz.data._results import Result
from pyxtviz.data.events.event_window_lines import check_window

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_WINDOW", "PretrendCheckData", "pretrend_check"]

#: The default window, in steps from the event.
DEFAULT_WINDOW: Final = (-5, 3)

register_messages(
    "viz",
    {
        "viz.option.pt_window": {
            "en": "window must start before the event (start < 0) to have periods to compare, "
            "got {window!r}.",
            "fr": "window doit commencer avant l'événement (début < 0) pour avoir des périodes à "
            "comparer, reçu {window!r}.",
        },
        "viz.option.pt_empty": {
            "en": "no cohort has both treated units observed before its event and control units "
            "(not yet or never treated) observed on the same dates in the window {window!r}, so "
            "there is nothing to compare.",
            "fr": "aucune cohorte n'a à la fois des unités traitées observées avant son événement "
            "et des unités témoins (pas encore ou jamais traitées) observées aux mêmes dates "
            "dans la fenêtre {window!r}, il n'y a rien à comparer.",
        },
    },
)


@dataclass(frozen=True)
class PretrendCheckData(Result):
    """What ``pretrend_check`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    event
        The indicator or the event period column that defined the events.
    steps
        Every step from the first to the last of the window.
    treated_mean, treated_count
        At each step, the mean of the shifted variable over the treated (unit, cohort) pairs
        observed there, and how many they are.
    control_mean, control_count
        The same for the controls.
    gap
        ``treated_mean - control_mean`` at each step.
    slope
        Least-squares slope of the gap over the steps before the event (per period).
    n_treated, n_control
        Distinct treated units and distinct control units that contribute.
    n_cohorts, n_skipped, n_dropped
        Cohorts compared, cohorts left out for want of controls or of a pre-event observation, and
        treated units with no observation before their event.
    """

    variable: str
    automatic: bool
    event: str
    steps: IntArray
    treated_mean: FloatArray
    treated_count: IntArray
    control_mean: FloatArray
    control_count: IntArray
    gap: FloatArray
    slope: float
    n_treated: int
    n_control: int
    n_cohorts: int
    n_skipped: int
    n_dropped: int

    def to_frame(self) -> pd.DataFrame:
        """Return the two means and the gap at each step.

        Returns
        -------
        pandas.DataFrame
            One row per step (index ``step``): ``treated``, ``control``, ``gap`` and the two counts.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "treated": self.treated_mean,
                "control": self.control_mean,
                "gap": self.gap,
                "treated_count": self.treated_count,
                "control_count": self.control_count,
            },
            index=pd.Index(self.steps, name="step"),
        )


def pretrend_check(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: Sequence[int | None] | None = DEFAULT_WINDOW,
    lang: Lang | None = None,
) -> PretrendCheckData:
    """Compare treated units and not-yet-treated units around the event, shifted by their past.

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
        ``(start, end)`` in steps from the event, ``start < 0 <= end`` (default ``(-5, 3)``);
        either end ``None`` for as far as the data go.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    PretrendCheckData
        The two shifted means, the gap and its slope before the event.

    Raises
    ------
    VizError
        If ``window`` is invalid or has no period before the event, the event is not defined, or
        no cohort can be compared.
    DataError
        If a column is not in the panel or is not numeric.
    """
    low, high = check_window(window, lang)
    if low == 0:
        key = "viz.option.pt_window"
        raise VizError(message(key, lang, window=window), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    events = find_events(panel, arrays, indicator=indicator, event_period=event_period, lang=lang)
    y = arrays.values[:, 0]
    unit_of_row, position = arrays.unit_of_row, arrays.time_index
    n_units = arrays.n_units
    span = int(np.max(position)) - int(np.min(position))
    start = -span if low is None else low
    end = span if high is None else high
    steps = np.arange(start, end + 1, dtype=np.int64)
    width = steps.size
    event_of_row = events.event[unit_of_row]
    ahead = np.where(event_of_row == NEVER, np.iinfo(np.int64).max, event_of_row)
    total = np.zeros((2, width))
    number = np.zeros((2, width), dtype=np.int64)
    used = np.zeros((2, n_units), dtype=bool)
    n_cohorts = n_skipped = 0
    treated_with_pre = np.zeros(n_units, dtype=bool)
    treated_all = np.zeros(n_units, dtype=bool)
    finite = np.isfinite(y)
    for e in np.unique(events.event[events.treated]):
        step = position - int(e)
        inside = (step >= start) & (step <= end) & finite
        groups = (inside & (ahead == e), inside & (ahead > e))
        in_cohort = np.flatnonzero(events.event == e)
        treated_all[in_cohort] = True
        shifted: list[FloatArray] = []
        members: list[np.ndarray] = []
        pre_units: list[np.ndarray] = []
        for mask in groups:
            before = mask & (step < 0)
            weight = np.bincount(unit_of_row[before], weights=y[before], minlength=n_units)
            count = np.bincount(unit_of_row[before], minlength=n_units)
            base = np.where(count > 0, weight / np.maximum(count, 1), np.nan)
            pre_units.append(count > 0)
            keep = mask & (count[unit_of_row] > 0)
            shifted.append(y - base[unit_of_row])
            members.append(keep)
        if not members[0].any() or not members[1].any():
            n_skipped += 1
            continue
        n_cohorts += 1
        treated_with_pre[in_cohort] |= pre_units[0][in_cohort]
        for g in (0, 1):
            slot = (step[members[g]] - start).astype(np.int64)
            total[g] += np.bincount(slot, weights=shifted[g][members[g]], minlength=width)
            number[g] += np.bincount(slot, minlength=width)
            used[g, np.unique(unit_of_row[members[g]])] = True
    if n_cohorts == 0:
        key = "viz.option.pt_empty"
        raise VizError(message(key, lang, window=window), key=key)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(number > 0, total / np.maximum(number, 1), np.nan)
    gap = mean[0] - mean[1]
    pre = (steps < 0) & np.isfinite(gap)
    slope = float(np.polyfit(steps[pre], gap[pre], 1)[0]) if pre.sum() >= 2 else float("nan")
    return PretrendCheckData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        event=events.name,
        steps=steps,
        treated_mean=mean[0],
        treated_count=number[0],
        control_mean=mean[1],
        control_count=number[1],
        gap=gap,
        slope=slope,
        n_treated=int(used[0].sum()),
        n_control=int(used[1].sum()),
        n_cohorts=n_cohorts,
        n_skipped=n_skipped,
        n_dropped=int((treated_all & ~treated_with_pre).sum()),
    )
