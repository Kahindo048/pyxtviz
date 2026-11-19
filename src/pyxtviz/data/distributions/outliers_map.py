"""``pyxtviz.data.outliers_map``: which observations are unusual for their own unit.

An observation is an *outlier within its unit* when its modified z-score, computed from the median
and the median absolute deviation of the values of its unit (``0.6745 (x - median) / MAD``), is
larger than ``threshold`` in absolute value.  The scores are those of
``pyxtpanel.PanelData.within_outliers`` (they are computed on the whole history of each unit, then
cut to the window); a unit needs ``min_obs`` values to be scored.  The map keeps the
``MAX_UNITS`` units with the most flagged observations.
"""

from __future__ import annotations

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
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_UNITS", "OutliersMapData", "outliers_map"]

#: Units drawn at most (the ones with the most flagged observations).
MAX_UNITS: Final = 60

register_messages(
    "viz",
    {
        "viz.option.om_threshold": {
            "en": "threshold={threshold!r}: give a positive number (the usual choice is 3.5).",
            "fr": "threshold={threshold!r} : donnez un nombre positif (le choix usuel est 3,5).",
        },
    },
)


@dataclass(frozen=True)
class OutliersMapData(Result):
    """What ``outliers_map`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    threshold
        Absolute modified z-score above which an observation is flagged.
    labels
        Identifier of each unit drawn, the one with the most flagged observations first.
    positions
        Calendar position of each period, from the first to the last of the window.
    score
        ``(n_units, n_periods)`` modified z-score of each observation (``NaN`` where missing or
        not scored).
    n_flagged
        Flagged observations of each unit drawn (in the window).
    n_units, n_units_flagged, n_scored, n_flagged_total
        Units of the panel, units with a flagged observation, observations scored and observations
        flagged, all in the window.
    """

    variable: str
    automatic: bool
    threshold: float
    labels: np.ndarray
    positions: IntArray
    score: FloatArray
    n_flagged: IntArray
    n_units: int
    n_units_flagged: int
    n_scored: int
    n_flagged_total: int

    @property
    def flagged(self) -> np.ndarray:
        """``(n_units, n_periods)`` whether each observation is flagged."""
        mask: np.ndarray = np.abs(self.score) > self.threshold
        return mask

    def to_frame(self) -> pd.DataFrame:
        """Return the flagged observations as a table.

        Returns
        -------
        pandas.DataFrame
            One row per flagged observation among the units drawn: ``unit``, ``position`` and
            ``score``, the largest absolute score first.
        """
        import pandas as pd

        row, column = np.nonzero(self.flagged)
        frame = pd.DataFrame(
            {
                "unit": self.labels[row],
                "position": self.positions[column],
                "score": self.score[row, column],
            }
        )
        return frame.reindex(frame["score"].abs().sort_values(ascending=False).index).reset_index(
            drop=True
        )


def outliers_map(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    threshold: float = 3.5,
    time: Any = None,
    lang: Lang | None = None,
) -> OutliersMapData:
    """Flag the observations that are unusual for their unit.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel`` panel).
    variable
        A column; when omitted, the first numeric variable that changes over time.
    threshold
        Absolute modified z-score above which an observation is flagged (default 3.5).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    OutliersMapData
        The scores of the units with the most flagged observations.

    Raises
    ------
    VizError
        If ``threshold`` is not a positive number, or the time window holds no observation.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float, np.integer, np.floating))
        or not np.isfinite(threshold)
        or threshold <= 0
    ):
        key = "viz.option.om_threshold"
        raise VizError(message(key, lang, threshold=threshold), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    result = panel.within_outliers(name, threshold=float(threshold))  # type: ignore[attr-defined]
    scores = result.scores.to_numpy(dtype=float)[arrays.source_row]
    scores = np.where(window.mask, scores, np.nan)
    unit, period = arrays.unit_of_row, arrays.time_index
    low, high = int(np.min(period[window.mask])), int(np.max(period[window.mask]))
    flagged = np.abs(scores) > threshold  # NaN compares false
    per_unit = np.bincount(unit[flagged], minlength=arrays.n_units)
    largest = np.zeros(arrays.n_units)
    np.maximum.at(largest, unit[np.isfinite(scores)], np.abs(scores[np.isfinite(scores)]))
    drawn = np.lexsort((arrays.unit_labels.astype(str), -largest, -per_unit))[:MAX_UNITS]
    drawn = drawn[per_unit[drawn] > 0] if (per_unit > 0).any() else drawn[:0]
    row_of_unit = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_unit[drawn] = np.arange(drawn.size)
    grid = np.full((drawn.size, high - low + 1), np.nan)
    shown = (row_of_unit[unit] >= 0) & window.mask
    grid[row_of_unit[unit[shown]], period[shown] - low] = scores[shown]
    return OutliersMapData(
        variable=name,
        automatic=found.automatic,
        threshold=float(threshold),
        labels=arrays.unit_labels[drawn],
        positions=np.arange(low, high + 1, dtype=np.int64),
        score=grid,
        n_flagged=per_unit[drawn].astype(np.int64),
        n_units=arrays.n_units,
        n_units_flagged=int((per_unit > 0).sum()),
        n_scored=int(np.isfinite(scores).sum()),
        n_flagged_total=int(flagged.sum()),
    )
