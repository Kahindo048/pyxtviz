"""``pyxtviz.data.duration_hist``: how long the spells of a state last, and how many survive.

The spells come from ``PanelData.spells`` of ``pyxtpanel`` (a maximal run of consecutive periods in
which a unit has the same observed value; a change of value, a calendar gap or a missing value ends
it).  Only the spells of one state are kept (the largest value of the variable unless the call
names one).  A spell whose end is the last observation of its unit is *cut*: it may go on, so its
length is a lower bound; one whose start is the first observation of its unit is cut at the start.

* The histogram counts the spells by length: the complete ones, and the cut ones apart.  Beyond
  ``MAX_BARS`` lengths, equal bins of ``bin_width`` lengths.
* The survival curve is the Kaplan-Meier estimate: the share of spells still going ``t`` periods
  after their start, a spell cut at the end counting as censored (it survived at least its length).
  Spells cut at the start are left out of it (their start is not observed), and counted.  A calendar
  gap or a missing value counts as an end, as ``spells`` does, so the curve is a lower estimate of
  survival when values are missing at random.
"""

from __future__ import annotations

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
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_BARS", "MAX_STATES", "DurationHistData", "duration_hist"]

#: The variable must have at most this many distinct values (a discrete state).
MAX_STATES: Final = 50

#: The histogram has at most this many bars.
MAX_BARS: Final = 40

register_messages(
    "viz",
    {
        "viz.option.dh_states": {
            "en": "{name!r} has {count} distinct values (limit {limit}); spells need a discrete "
            "state, such as a 0/1 indicator.",
            "fr": "« {name} » a {count} valeurs distinctes (limite {limit}) ; les épisodes "
            "exigent un état discret, comme un indicateur 0/1.",
        },
        "viz.option.dh_state": {
            "en": "state={state!r} is not a value of {name!r}; its values are {values}.",
            "fr": "state={state!r} n'est pas une valeur de « {name} » ; ses valeurs sont {values}.",
        },
        "viz.option.dh_none": {
            "en": "{name!r} is never {state}, so there is no spell to count.",
            "fr": "« {name} » ne vaut jamais {state}, il n'y a aucun épisode à compter.",
        },
    },
)


@dataclass(frozen=True)
class DurationHistData(Result):
    """What ``duration_hist`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    state
        The value of the variable whose spells are counted.
    automatic_state
        Whether the call named no state and the largest value was taken.
    bin_start, bin_width
        First length of each bar of the histogram, and the number of lengths in a bar.
    complete, cut
        Spells in each bar: neither end cut; and those cut at an end.
    times, at_risk, ended, censored, survival
        At each length ``t`` from 1 to the longest spell whose start is observed: the spells still
        going at the start of ``t`` periods (at risk), those that end exactly there, those cut at
        the end exactly there, and the Kaplan-Meier survival.
    n_spells, n_complete, n_cut, n_cut_start
        Spells of the state, the complete ones (neither end cut), those cut at the end, and those
        cut at the start (left out of the survival).
    median
        First length at which the survival falls to 0.5 or below, ``NaN`` if it never does.
    mean_complete
        Mean length of the complete spells (``NaN`` when there is none).
    """

    variable: str
    automatic: bool
    state: float
    automatic_state: bool
    bin_start: IntArray
    bin_width: int
    complete: IntArray
    cut: IntArray
    times: IntArray
    at_risk: IntArray
    ended: IntArray
    censored: IntArray
    survival: FloatArray
    n_spells: int
    n_complete: int
    n_cut: int
    n_cut_start: int
    median: float
    mean_complete: float

    def to_frame(self) -> pd.DataFrame:
        """Return the survival table.

        Returns
        -------
        pandas.DataFrame
            One row per length (index ``length``): ``at_risk``, ``ended``, ``censored`` and
            ``survival``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "at_risk": self.at_risk,
                "ended": self.ended,
                "censored": self.censored,
                "survival": self.survival,
            },
            index=pd.Index(self.times, name="length"),
        )


def duration_hist(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    lang: Lang | None = None,
) -> DurationHistData:
    """Count the spells of a state by length and estimate how many survive.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete variable (a column with at most :data:`MAX_STATES` distinct values); when
        omitted, the first numeric variable that changes over time.
    state
        The value whose spells are counted (default: the largest value of the variable).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    DurationHistData
        The histogram and the survival table.

    Raises
    ------
    VizError
        If the variable is not discrete or ``state`` is not one of its values.
    DataError
        If the column is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    name = found.names("variable")[0]
    y = found.arrays.values[:, 0]
    levels = np.unique(y[np.isfinite(y)])
    if levels.size > MAX_STATES:
        key = "viz.option.dh_states"
        raise VizError(
            message(key, lang, name=name, count=int(levels.size), limit=MAX_STATES), key=key
        )
    if state is not None:
        good = (
            isinstance(state, (int, float, np.integer, np.floating))
            and not isinstance(state, bool)
            and bool(np.any(levels == state))
        )
        if not good:
            shown = ", ".join(f"{v:g}" for v in levels[:10]) + (", ..." if levels.size > 10 else "")
            key = "viz.option.dh_state"
            raise VizError(message(key, lang, state=state, name=name, values=shown), key=key)
    chosen = float(levels[-1]) if state is None else float(state)
    table = panel.spells(name, max_states=MAX_STATES).spells  # type: ignore[attr-defined]
    table = table[table["state"] == chosen]
    if len(table) == 0:
        key = "viz.option.dh_none"
        raise VizError(message(key, lang, name=name, state=f"{chosen:g}"), key=key)
    length = table["length"].to_numpy(dtype=np.int64)
    open_start = table["open_start"].to_numpy(dtype=bool)
    open_end = table["open_end"].to_numpy(dtype=bool)
    longest = int(length.max())
    width = max(1, -(-longest // MAX_BARS))
    bars = -(-longest // width)
    slot = (length - 1) // width
    cut_spell = open_start | open_end
    complete = np.bincount(slot[~cut_spell], minlength=bars).astype(np.int64)
    cut = np.bincount(slot[cut_spell], minlength=bars).astype(np.int64)
    tracked = ~open_start
    horizon = int(length[tracked].max()) if tracked.any() else 0  # beyond it nobody is at risk
    times = np.arange(1, horizon + 1, dtype=np.int64)
    at_risk = np.bincount(length[tracked], minlength=longest + 1)[::-1].cumsum()[::-1][
        1 : horizon + 1
    ]
    ended = np.bincount(length[tracked & ~open_end], minlength=longest + 1)[1 : horizon + 1]
    censored = np.bincount(length[tracked & open_end], minlength=longest + 1)[1 : horizon + 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        hazard = np.where(at_risk > 0, ended / np.maximum(at_risk, 1), 0.0)
    survival = np.cumprod(1.0 - hazard)
    below = np.flatnonzero(survival <= 0.5)
    complete_lengths = length[~cut_spell]
    return DurationHistData(
        variable=name,
        automatic=found.automatic,
        state=chosen,
        automatic_state=state is None,
        bin_start=(np.arange(bars, dtype=np.int64) * width + 1),
        bin_width=int(width),
        complete=complete,
        cut=cut,
        times=times,
        at_risk=at_risk.astype(np.int64),
        ended=ended.astype(np.int64),
        censored=censored.astype(np.int64),
        survival=survival,
        n_spells=int(len(table)),
        n_complete=int((~cut_spell).sum()),
        n_cut=int(open_end.sum()),
        n_cut_start=int(open_start.sum()),
        median=float(times[below[0]]) if below.size else float("nan"),
        mean_complete=float(complete_lengths.mean()) if complete_lengths.size else float("nan"),
    )
