"""``pyxtviz.data.variance_decomposition``: how much of a variable varies between units or within.

For each variable, the standard deviations of Stata's ``xtsum`` (and ``PanelData.xtsum`` of
``pyxtpanel``): the overall one, the *between* one (of the unit means) and the *within* one (of the
deviations from each unit's mean, with the divisor ``N - 1`` of ``xtsum``).  The relative size of
the within variation is ``within_share = s_w^2 / (s_b^2 + s_w^2)``, the diagnostic ``pyxtpanel``
adds to ``xtsum``; the between share is its complement.  A variable that does not change within
units has a within share of 0 (a fixed effect absorbs it); one that does not differ between units
has a between share of 0.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["VarianceDecompositionData", "variance_decomposition"]


@dataclass(frozen=True)
class VarianceDecompositionData(Result):
    """What ``variance_decomposition`` draws.

    Attributes
    ----------
    names
        The variables, in the order asked (canonical names, ``"D.x"`` for a term).
    sd_overall, sd_between, sd_within
        The three standard deviations of each variable (``NaN`` when there are too few values).
    n_obs, n_units
        Observations and units with a value, for each variable.
    automatic
        Whether the call named no variable and these were chosen.
    """

    names: tuple[str, ...]
    sd_overall: FloatArray
    sd_between: FloatArray
    sd_within: FloatArray
    n_obs: IntArray
    n_units: IntArray
    automatic: bool = False

    @property
    def within_share(self) -> FloatArray:
        """``s_w^2 / (s_b^2 + s_w^2)`` of each variable (``NaN`` when both are 0 or missing)."""
        spread = self.sd_between**2 + self.sd_within**2
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(spread > 0, self.sd_within**2 / spread, np.nan)

    @property
    def between_share(self) -> FloatArray:
        """The complement of ``within_share``."""
        return 1.0 - self.within_share

    def to_frame(self) -> pd.DataFrame:
        """Return the table by variable.

        Returns
        -------
        pandas.DataFrame
            One row per variable: ``n_obs``, ``n_units``, ``sd_overall``, ``sd_between``,
            ``sd_within``, ``between_share`` and ``within_share``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "n_units": self.n_units,
                "sd_overall": self.sd_overall,
                "sd_between": self.sd_between,
                "sd_within": self.sd_within,
                "between_share": self.between_share,
                "within_share": self.within_share,
            },
            index=pd.Index(self.names, name="variable"),
        )


def _spread(x: FloatArray, unit: IntArray, n_units: int) -> tuple[float, float, float, int, int]:
    """Overall, between and within standard deviations (as ``xtsum``), and the counts."""
    nan = float("nan")
    keep = ~np.isnan(x)
    values, codes = x[keep], unit[keep]
    count = values.size
    if count == 0:
        return nan, nan, nan, 0, 0
    size = np.bincount(codes, minlength=n_units)
    present = size > 0
    unit_mean = np.bincount(codes, weights=values, minlength=n_units)[present] / size[present]
    n = int(present.sum())
    deviation = (
        values
        - (np.bincount(codes, weights=values, minlength=n_units) / np.maximum(size, 1))[codes]
    )
    sd = float(values.std(ddof=1)) if count > 1 else nan
    sd_b = float(unit_mean.std(ddof=1)) if n > 1 else nan
    sd_w = float(np.sqrt(np.sum(deviation**2) / (count - 1))) if count > 1 else nan
    return sd, sd_b, sd_w, count, n


def variance_decomposition(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    lang: Lang | None = None,
) -> VarianceDecompositionData:
    """Compute the overall, between and within standard deviations of each variable.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Columns or Stata-style terms (``"D.x"``); when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    VarianceDecompositionData
        The standard deviations and the shares.

    Raises
    ------
    VizError
        If no variable can be chosen.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variables=variables, auto="variables", lang=lang)
    arrays = found.arrays
    values = found.values("variables")
    stats = np.array(
        [_spread(values[:, j], arrays.unit_of_row, arrays.n_units) for j in range(values.shape[1])]
    )
    return VarianceDecompositionData(
        names=found.names("variables"),
        sd_overall=stats[:, 0],
        sd_between=stats[:, 1],
        sd_within=stats[:, 2],
        n_obs=stats[:, 3].astype(np.int64),
        n_units=stats[:, 4].astype(np.int64),
        automatic=found.automatic,
    )
