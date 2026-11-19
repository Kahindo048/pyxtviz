"""``pyxtviz.data.variation_scatter``: how much each variable varies within units.

Two numbers for each variable.  The *within share of the variance* is the variance of the values
once each unit's mean is removed, over the variance of the variable (what ``residual_variation`` of
``pyxtpanel`` reports for the ``within`` transformation): it says how much a unit effect leaves of
the variable.  The *share of the units that change* is the share of the units (with a value) that
take two different values (``share_units_varying`` of ``PanelData.variation``): a variable that no
unit changes cannot have a within effect.  Each variable also gets the ``kind`` of ``variation``:
``constant``, ``time_invariant``, ``common`` (the same for all units in each period) or
``varying``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import all_numeric_variables, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["KINDS", "VariationScatterData", "variation_scatter"]

#: What a variable can be, in the words of ``PanelData.variation``.
KINDS = ("constant", "time_invariant", "common", "varying")


@dataclass(frozen=True)
class VariationScatterData(Result):
    """What ``variation_scatter`` draws.

    Attributes
    ----------
    names
        The variables, in the order asked.
    within_share
        Variance of the within values over the variance of the variable, between 0 and 1 (``NaN``
        for a variable with fewer than two values or no variance).
    units_varying_share
        Share of the units with a value that take at least two different values (``NaN`` if no
        unit has a value).
    units, units_varying
        Units with a value, and among them the units that change.
    kinds
        ``"constant"``, ``"time_invariant"``, ``"common"`` or ``"varying"`` for each variable.
    automatic
        Whether the call named no variable and these were chosen.
    """

    names: tuple[str, ...]
    within_share: FloatArray
    units_varying_share: FloatArray
    units: IntArray
    units_varying: IntArray
    kinds: tuple[str, ...]
    automatic: bool = False

    def to_frame(self) -> pd.DataFrame:
        """Return the table by variable.

        Returns
        -------
        pandas.DataFrame
            One row per variable: ``within_share``, ``units``, ``units_varying``,
            ``share_units_varying`` and ``kind``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "within_share": self.within_share,
                "units": self.units,
                "units_varying": self.units_varying,
                "share_units_varying": self.units_varying_share,
                "kind": list(self.kinds),
            },
            index=pd.Index(self.names, name="variable"),
        )


def variation_scatter(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    lang: Lang | None = None,
) -> VariationScatterData:
    """Measure how much each variable varies within units.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first 40 numeric variables of
        the panel (with a warning if there are more).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    VariationScatterData
        The two shares and the kind of each variable.

    Raises
    ------
    VizError
        If the panel has no numeric variable and none is given.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    asked = variables if variables is not None else all_numeric_variables(panel, lang=lang)
    found = resolve_variables(panel, variables=asked, lang=lang)
    arrays = found.arrays
    values = found.values("variables")
    starts = arrays.offsets[:-1]
    by_period = np.argsort(arrays.time_index, kind="stable")
    sorted_period = arrays.time_index[by_period]
    period_starts = np.flatnonzero(np.r_[True, sorted_period[1:] != sorted_period[:-1]])

    k = values.shape[1]
    within_share, units_share = np.full(k, np.nan), np.full(k, np.nan)
    units, changing = np.zeros(k, dtype=np.int64), np.zeros(k, dtype=np.int64)
    kinds: list[str] = []
    for j in range(k):
        x = values[:, j]
        seen = ~np.isnan(x)
        low, high = np.fmin.reduceat(x, starts), np.fmax.reduceat(x, starts)
        has = ~np.isnan(low)
        varies_unit = has & (high > low)
        units[j], changing[j] = int(has.sum()), int(varies_unit.sum())
        if has.any():
            units_share[j] = changing[j] / units[j]
        if seen.sum() > 1:
            total = float(np.var(x[seen], ddof=1))
            size = np.bincount(arrays.unit_of_row[seen], minlength=arrays.n_units)
            mean = np.bincount(arrays.unit_of_row[seen], weights=x[seen], minlength=arrays.n_units)
            moved = x[seen] - (mean / np.maximum(size, 1))[arrays.unit_of_row[seen]]
            if total > 0:
                within_share[j] = float(np.var(moved, ddof=1)) / total
        low_t = np.fmin.reduceat(x[by_period], period_starts)
        high_t = np.fmax.reduceat(x[by_period], period_starts)
        varies_period = ~np.isnan(low_t) & (high_t > low_t)
        if not seen.any() or float(np.min(x[seen])) == float(np.max(x[seen])):
            kinds.append("constant")
        elif not varies_unit.any():
            kinds.append("time_invariant")
        elif not varies_period.any():
            kinds.append("common")
        else:
            kinds.append("varying")
    return VariationScatterData(
        names=found.names("variables"),
        within_share=within_share,
        units_varying_share=units_share,
        units=units,
        units_varying=changing,
        kinds=tuple(kinds),
        automatic=variables is None,
    )
