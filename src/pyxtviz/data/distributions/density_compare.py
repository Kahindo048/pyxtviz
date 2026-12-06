"""``pyxtviz.data.density_compare``: the density of a variable in two (or a few) groups or periods.

The density of the values of each group (Gaussian kernel, one bandwidth for all the groups: that of
Silverman's rule on the pooled values, so that the curves differ by the data and not by the
smoothing) on one grid, with the median of each.  Groups come from a column (``by``), or from the
time variable to compare periods (``by="year"`` with a ``time`` window of two periods).  At most
``MAX_COMPARED`` groups are kept (the heaviest; the others are gathered in one).  For exactly two
groups the *overlap* is also computed: the area shared by the two densities, from 0 (nothing in
common) to 1 (the same distribution).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._density import density, grid_for, silverman
from pyxtviz.data._group_values import group_samples
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_COMPARED", "DensityCompareData", "density_compare"]

#: Groups told apart at most.
MAX_COMPARED: Final = 4


@dataclass(frozen=True)
class DensityCompareData(Result):
    """What ``density_compare`` draws.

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
    grid
        The values the densities are evaluated at.
    density
        ``(n_groups, n_grid)`` density of each group.
    median, mean
        Median and mean of each group.
    n_obs
        Values of each group.
    bandwidth
        The bandwidth used for every group.
    overlap
        Area shared by the two densities when exactly two groups are compared, else ``None``.
    """

    variable: str
    automatic: bool
    by: str
    labels: tuple[Any, ...]
    pooled: int
    grid: FloatArray
    density: FloatArray
    median: FloatArray
    mean: FloatArray
    n_obs: IntArray
    bandwidth: float
    overlap: float | None

    def to_frame(self) -> pd.DataFrame:
        """Return the densities as a table.

        Returns
        -------
        pandas.DataFrame
            One row per group (index ``group``), one column per grid value.
        """
        import pandas as pd

        names = ["other" if label is None else str(label) for label in self.labels]
        return pd.DataFrame(
            self.density,
            index=pd.Index(names, name="group"),
            columns=pd.Index(self.grid, name="value"),
        )


def density_compare(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    time: Any = None,
    lang: Lang | None = None,
) -> DensityCompareData:
    """Estimate the density of a variable in each group.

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
    DensityCompareData
        The densities.

    Raises
    ------
    VizError
        If ``by`` is missing or no group has a value of the variable in the window.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    samples = group_samples(panel, variable, by, time, limit=MAX_COMPARED, lang=lang)
    pooled_values = np.concatenate(samples.values)
    bandwidth = silverman(pooled_values)
    grid = grid_for(pooled_values, bandwidth)
    rows = np.array([density(v, grid, bandwidth) for v in samples.values])
    overlap = None
    if samples.n_groups == 2:
        # the trapezoid rule by hand: ``np.trapezoid`` exists from numpy 2.0 only
        common = np.minimum(rows[0], rows[1])
        overlap = float(np.sum(np.diff(grid) * (common[1:] + common[:-1])) / 2)
    return DensityCompareData(
        variable=samples.variable,
        automatic=samples.automatic,
        by=samples.by,
        labels=samples.labels,
        pooled=samples.pooled,
        grid=grid,
        density=rows,
        median=np.array([float(np.median(v)) for v in samples.values]),
        mean=np.array([float(np.mean(v)) for v in samples.values]),
        n_obs=np.array([v.size for v in samples.values], dtype=np.int64),
        bandwidth=bandwidth,
        overlap=overlap,
    )
