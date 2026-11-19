"""``pyxtviz.data.ecdf_by_group``: the distribution function of a variable in each group.

The empirical distribution function ``F(x)`` is the share of the values that do not exceed ``x``.
Two groups (or two periods: ``by="year"`` with a time window of two periods) have the same
distribution when their functions coincide; the largest vertical gap between two functions is the
statistic of the Kolmogorov-Smirnov test, reported when exactly two groups are compared (the test
treats the observations as independent, which the rows of a panel are not: read it as a measure of
the gap, not as a test of the panel).  A group of more than ``MAX_POINTS`` values is drawn at that
many evenly spaced order statistics, ends included.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._group_values import group_samples
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_POINTS", "EcdfByGroupData", "ecdf_by_group"]

#: Points drawn per group at most.
MAX_POINTS: Final = 800


@dataclass(frozen=True)
class EcdfByGroupData(Result):
    """What ``ecdf_by_group`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    by
        The column that defines the groups.
    labels
        The value of each group, ``None`` for the group that gathers the others.
    pooled
        Number of groups gathered in the last one.
    x, cdf
        For each group, the values drawn (increasing) and the distribution function at them.
    n_obs, n_units
        Values and units of each group.
    median
        Median of each group.
    ks_statistic, ks_pvalue
        Kolmogorov-Smirnov statistic and p-value when exactly two groups are compared, else
        ``None``.
    """

    variable: str
    automatic: bool
    by: str
    labels: tuple[Any, ...]
    pooled: int
    x: tuple[FloatArray, ...]
    cdf: tuple[FloatArray, ...]
    n_obs: IntArray
    n_units: IntArray
    median: FloatArray
    ks_statistic: float | None
    ks_pvalue: float | None

    def to_frame(self) -> pd.DataFrame:
        """Return the points drawn as a table.

        Returns
        -------
        pandas.DataFrame
            One row per point: ``group``, ``x`` and ``cdf``.
        """
        import pandas as pd

        names = ["other" if label is None else str(label) for label in self.labels]
        return pd.concat(
            [
                pd.DataFrame({"group": name, "x": x, "cdf": f})
                for name, x, f in zip(names, self.x, self.cdf, strict=True)
            ],
            ignore_index=True,
        )


def ecdf_by_group(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    time: Any = None,
    lang: Lang | None = None,
) -> EcdfByGroupData:
    """Compute the empirical distribution function of a variable in each group.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    by
        Required: the column (or index level, such as the time variable) that defines the groups.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EcdfByGroupData
        The functions.

    Raises
    ------
    VizError
        If ``by`` is missing or no group has a value of the variable in the window.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    samples = group_samples(panel, variable, by, time, lang=lang)
    xs, fs = [], []
    for values in samples.values:
        n = values.size
        keep = np.unique(np.round(np.linspace(0, n - 1, min(n, MAX_POINTS))).astype(np.int64))
        xs.append(values[keep])
        fs.append((keep + 1) / n)
    ks_statistic = ks_pvalue = None
    if samples.n_groups == 2:
        from scipy.stats import ks_2samp

        test = ks_2samp(samples.values[0], samples.values[1])
        ks_statistic, ks_pvalue = float(test.statistic), float(test.pvalue)
    return EcdfByGroupData(
        variable=samples.variable,
        automatic=samples.automatic,
        by=samples.by,
        labels=samples.labels,
        pooled=samples.pooled,
        x=tuple(xs),
        cdf=tuple(fs),
        n_obs=np.array([v.size for v in samples.values], dtype=np.int64),
        n_units=samples.n_units,
        median=np.array([float(np.median(v)) for v in samples.values]),
        ks_statistic=ks_statistic,
        ks_pvalue=ks_pvalue,
    )
