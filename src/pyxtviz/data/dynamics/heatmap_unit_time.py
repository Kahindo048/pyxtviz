"""``pyxtviz.data.heatmap_unit_time``: the value of a variable for every unit and every period.

A matrix of one row per unit and one column per period of the calendar (from the first period
observed in the window to the last), holding the variable, ``NaN`` where the unit is not observed
or the value is missing.  The units are put in order of their mean (the highest first) or in the
order of the panel, so that the general shape of the variable, and which units sit high or low, can
be read.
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
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["SORTS", "HeatmapUnitTimeData", "check_sort", "heatmap_unit_time"]

#: The orders of the rows.
SORTS: Final = ("mean", "unit")

register_messages(
    "viz",
    {
        "viz.option.hut_sort": {
            "en": "sort must be 'mean' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'mean' ou 'unit', reçu {sort!r}.",
        },
    },
)


@dataclass(frozen=True)
class HeatmapUnitTimeData(Result):
    """What ``heatmap_unit_time`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    grid
        ``(n_units, n_periods)`` values, ``NaN`` where the unit is not observed or the value is
        missing; rows in the order drawn (top to bottom).
    positions
        Calendar position of each column.
    labels
        Identifier of the unit of each row.
    window
        The part of the calendar drawn.
    """

    variable: str
    automatic: bool
    grid: FloatArray
    positions: IntArray
    labels: np.ndarray
    window: TimeWindow

    @property
    def n_units(self) -> int:
        """Units drawn (those with a row in the window)."""
        return int(self.grid.shape[0])

    @property
    def share_observed(self) -> float:
        """Share of the cells that hold a value."""
        return float(np.isfinite(self.grid).mean()) if self.grid.size else float("nan")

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


def check_sort(sort: Any, lang: Lang | None) -> Literal["mean", "unit"]:
    """Check the argument ``sort`` and return it.

    Parameters
    ----------
    sort
        Should be ``"mean"`` or ``"unit"``.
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
    if sort == "mean":
        return "mean"
    if sort == "unit":
        return "unit"
    raise VizError(message("viz.option.hut_sort", lang, sort=sort), key="viz.option.hut_sort")


def heatmap_unit_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    sort: Literal["mean", "unit"] = "mean",
    lang: Lang | None = None,
) -> HeatmapUnitTimeData:
    """Compute the matrix of a variable over the units and the periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"mean"`` (default: the unit with the highest mean first) or ``"unit"`` (the order of
        the panel).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    HeatmapUnitTimeData
        The matrix and the order of the units.

    Raises
    ------
    VizError
        If ``sort`` is invalid or the time window holds no observation.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    order = check_sort(sort, lang)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    period = arrays.time_index[window.mask]
    unit = arrays.unit_of_row[window.mask]
    low = int(np.min(period))
    width = int(np.max(period)) - low + 1
    full = np.full((arrays.n_units, width), np.nan)
    full[unit, period - low] = arrays.values[window.mask, 0]
    present = np.zeros(arrays.n_units, dtype=bool)
    present[unit] = True  # the units that have a row in the window
    rows = np.flatnonzero(present)
    if order == "mean":
        seen = np.isfinite(full[rows])
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = np.where(
                seen.any(axis=1),
                np.where(seen, full[rows], 0.0).sum(axis=1) / np.maximum(seen.sum(axis=1), 1),
                -np.inf,
            )
        rows = rows[np.argsort(-mean, kind="stable")]
    return HeatmapUnitTimeData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        grid=full[rows],
        positions=np.arange(low, low + width, dtype=np.int64),
        labels=arrays.unit_labels[rows],
        window=window,
    )
