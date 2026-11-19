"""``pyxtviz.data.residual_heatmap``: where the large residuals are, unit by period.

The residuals are a column of the panel (see :mod:`pyxtviz.data.residual_qq`).  A matrix of one row
per unit and one column per period of the calendar holding the residual, ``NaN`` where the unit is
not observed or the residual is missing.  By default each residual is divided by the standard
deviation of all the residuals (``standardize=True``) so that the scale reads in standard
deviations, and a *large* residual is one beyond ``threshold`` of them (3 by default, a common
rule, not a test).  With ``within=True`` the mean of each unit is removed first, as in the
residuals of a fixed-effects fit.  The units are put in order of their largest absolute residual
(``sort="size"``), or in the order of the panel.  A horizontal band of large residuals is a unit
badly fitted, a vertical one a period that no unit's model explains.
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
from pyxtviz.data._common import TimeWindow, resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_THRESHOLD", "SORTS", "ResidualHeatmapData", "residual_heatmap"]

#: The size beyond which a residual is called large, in standard deviations.
DEFAULT_THRESHOLD: Final = 3.0

#: The orders of the rows.
SORTS: Final = ("size", "unit")

register_messages(
    "viz",
    {
        "viz.option.rhm_sort": {
            "en": "sort must be 'size' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'size' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.rhm_threshold": {
            "en": "threshold must be a positive number, got {threshold!r}.",
            "fr": "threshold doit être un nombre positif, reçu {threshold!r}.",
        },
        "viz.option.rhm_flat": {
            "en": "the residuals {name!r} have no spread (every value is the same), so there is "
            "nothing to map.",
            "fr": "les résidus « {name} » n'ont aucune dispersion (toutes les valeurs sont "
            "égales), il n'y a rien à cartographier.",
        },
    },
)


@dataclass(frozen=True)
class ResidualHeatmapData(Result):
    """What ``residual_heatmap`` draws.

    Attributes
    ----------
    variable
        Name of the column of residuals.
    automatic
        Whether the call named no variable and this one was chosen.
    within, standardize
        Whether the mean of each unit was removed, and whether the values are in standard
        deviations of the residuals.
    threshold
        Size beyond which a residual is called large (in the unit of the values).
    grid
        ``(n_units, n_periods)`` values, ``NaN`` where the unit is not observed or the residual is
        missing; rows in the order drawn (top to bottom).
    positions
        Calendar position of each column.
    labels
        Identifier of the unit of each row.
    scale
        The divisor of the residuals: their standard deviation (1 when not standardised).
    n_large, n_cells
        Cells beyond the threshold (in absolute value) and cells that hold a value.
    n_units_large
        Units with at least one large residual.
    window
        The part of the calendar drawn.
    """

    variable: str
    automatic: bool
    within: bool
    standardize: bool
    threshold: float
    grid: FloatArray
    positions: IntArray
    labels: np.ndarray
    scale: float
    n_large: int
    n_cells: int
    n_units_large: int
    window: TimeWindow

    @property
    def n_units(self) -> int:
        """Units drawn (those with a residual in the window)."""
        return int(self.grid.shape[0])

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


def residual_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = False,
    standardize: bool = True,
    threshold: float = DEFAULT_THRESHOLD,
    sort: str = "size",
    time: Any = None,
    lang: Lang | None = None,
) -> ResidualHeatmapData:
    """Lay the residuals out by unit and period and count the large ones.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals; when omitted, the first numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals first (default ``False``).
    standardize
        Divide by the standard deviation of all the residuals (default ``True``), so that the
        values and ``threshold`` are in standard deviations.
    threshold
        Absolute size beyond which a residual is called large, above 0 (default 3).
    sort
        ``"size"`` (default: the unit with the largest absolute residual first) or ``"unit"`` (the
        order of the panel).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ResidualHeatmapData
        The matrix, the order of the units and the count of large residuals.

    Raises
    ------
    VizError
        If ``sort`` or ``threshold`` is invalid, the window holds no residual, or they all are the
        same.
    DataError
        If the column is not in the panel or is not numeric.
    """
    if sort not in SORTS:
        key = "viz.option.rhm_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    if not (
        isinstance(threshold, (int, float, np.integer, np.floating))
        and not isinstance(threshold, bool)
        and threshold > 0
    ):
        key = "viz.option.rhm_threshold"
        raise VizError(message(key, lang, threshold=threshold), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    e = np.where(window.mask, arrays.values[:, 0], np.nan)
    unit = arrays.unit_of_row
    seen = np.isfinite(e)
    if within:
        count = np.bincount(unit[seen], minlength=arrays.n_units)
        total = np.bincount(unit[seen], weights=e[seen], minlength=arrays.n_units)
        e = e - (total / np.maximum(count, 1))[unit]
    spread = float(np.std(e[seen]))
    if spread <= 0:
        key = "viz.option.rhm_flat"
        raise VizError(message(key, lang, name=name), key=key)
    scale = spread if standardize else 1.0
    values = e / scale
    period = arrays.time_index[seen]
    low = int(np.min(period))
    width = int(np.max(period)) - low + 1
    full = np.full((arrays.n_units, width), np.nan)
    full[unit[seen], period - low] = values[seen]
    rows = np.flatnonzero(np.isfinite(full).any(axis=1))
    if sort == "size":
        biggest = np.nanmax(np.abs(full[rows]), axis=1)
        rows = rows[np.argsort(-biggest, kind="stable")]
    grid = full[rows]
    large = np.abs(grid) > threshold
    return ResidualHeatmapData(
        variable=name,
        automatic=found.automatic,
        within=bool(within),
        standardize=bool(standardize),
        threshold=float(threshold),
        grid=grid,
        positions=np.arange(low, low + width, dtype=np.int64),
        labels=arrays.unit_labels[rows],
        scale=float(scale),
        n_large=int(np.nansum(large)),
        n_cells=int(np.isfinite(grid).sum()),
        n_units_large=int(large.any(axis=1).sum()),
        window=window,
    )
