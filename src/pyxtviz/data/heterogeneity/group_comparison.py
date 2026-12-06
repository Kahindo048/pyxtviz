"""``pyxtviz.data.group_comparison``: how groups of units compare, over time and in distribution.

The groups are those of a column (``by``): the regions of the countries, the treated and the
control, a sector.  For each group, in each period, the median of the variable and its quartiles;
and over the whole window, the box-and-whisker numbers of all the group's values (quartiles,
whiskers at 1.5 interquartile ranges, values beyond).  A group is a set of rows, so a column that
changes within a unit (a treatment that switches on) groups the observations, not the units.  At
most ``MAX_GROUPS`` groups are kept apart (the most frequent ones, in the order of their labels);
the others are gathered into one last group, ``pooled``, so that the figure stays readable.  Rows
with no value of ``by`` belong to no group and are left out.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_by, resolve_time, resolve_variables
from pyxtviz.data._results import Result
from pyxtviz.data._summaries import period_quantiles

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_GROUPS", "WHISKER", "GroupComparisonData", "group_comparison"]

#: Groups kept apart; the others are gathered in one (the colours cannot be told apart beyond).
MAX_GROUPS: Final = 8

#: Reach of the whiskers, in interquartile ranges beyond the box.
WHISKER: Final = 1.5


@dataclass(frozen=True)
class GroupComparisonData(Result):
    """What ``group_comparison`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    by
        Name of the column that defines the groups.
    labels
        The value of ``by`` that defines each group, in the order drawn.
    pooled
        Number of groups gathered into the last one (0 when every group is kept apart); that last
        group has the label ``None``.
    n_obs, n_units
        Values and distinct units of each group.
    positions, q1, median, q3
        For each group, the calendar positions of its observed periods and the quartiles of its
        values in each.
    box_q1, box_median, box_q3, whisker_low, whisker_high
        The box-and-whisker numbers of each group over the whole window.
    outlier_group, outlier_value
        The values beyond the whiskers: the group (index into ``labels``) and the value.
    """

    variable: str
    automatic: bool
    by: str
    labels: tuple[Any, ...]
    pooled: int
    n_obs: IntArray
    n_units: IntArray
    positions: tuple[IntArray, ...]
    q1: tuple[FloatArray, ...]
    median: tuple[FloatArray, ...]
    q3: tuple[FloatArray, ...]
    box_q1: FloatArray
    box_median: FloatArray
    box_q3: FloatArray
    whisker_low: FloatArray
    whisker_high: FloatArray
    outlier_group: IntArray
    outlier_value: FloatArray

    @property
    def n_groups(self) -> int:
        """Number of groups drawn (the pooled one included)."""
        return len(self.labels)

    def to_frame(self) -> pd.DataFrame:
        """Return the box-and-whisker numbers of each group.

        Returns
        -------
        pandas.DataFrame
            One row per group (index ``group``): ``n_obs``, ``n_units``, ``q1``, ``median``,
            ``q3``, ``whisker_low``, ``whisker_high`` and ``n_outliers``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "n_units": self.n_units,
                "q1": self.box_q1,
                "median": self.box_median,
                "q3": self.box_q3,
                "whisker_low": self.whisker_low,
                "whisker_high": self.whisker_high,
                "n_outliers": np.bincount(self.outlier_group, minlength=self.n_groups),
            },
            index=pd.Index(list(self.labels), name="group"),
        )


def group_comparison(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    time: Any = None,
    lang: Lang | None = None,
) -> GroupComparisonData:
    """Compute the trajectory and the distribution of a variable in each group.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    by
        Required: the name of the column (or index level) that defines the groups, of any type,
        constant within the units or not.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    GroupComparisonData
        The numbers of each group.

    Raises
    ------
    VizError
        If ``by`` is not a name, or no group has a value in the window.
    DataError
        If the variable or ``by`` is not in the panel, or the variable is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    grouping = resolve_by(panel, arrays, by, constant_within_unit=False, lang=lang)
    if grouping is None:  # ``by`` is what this figure is about: it cannot do without it
        key = "viz.option.required"
        raise VizError(message(key, lang, option="by"), key=key)
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    usable = window.mask & (grouping.row_codes >= 0)
    counts = np.bincount(grouping.row_codes[usable & ~np.isnan(y)], minlength=grouping.n_groups)
    present = np.flatnonzero(counts > 0)
    if present.size == 0:
        key = "viz.option.variable_empty"
        raise VizError(message(key, lang, name=found.names("variable")[0]), key=key)
    kept = sorted(
        present[np.argsort(-counts[present], kind="stable")][:MAX_GROUPS].tolist()
    )  # the most frequent groups, in the order of their labels
    pooled = int(present.size - len(kept))
    slot = np.full(grouping.n_groups, -1, dtype=np.int64)
    slot[kept] = np.arange(len(kept))
    if pooled:
        slot[np.setdiff1d(present, kept)] = len(kept)
    group_of_row = np.where(grouping.row_codes >= 0, slot[np.maximum(grouping.row_codes, 0)], -1)
    labels = [grouping.labels[g] for g in kept] + ([None] if pooled else [])
    m = len(labels)

    positions: list[IntArray] = []
    q1s: list[FloatArray] = []
    medians: list[FloatArray] = []
    q3s: list[FloatArray] = []
    box = np.full((m, 5), np.nan)
    n_obs = np.zeros(m, dtype=np.int64)
    n_units = np.zeros(m, dtype=np.int64)
    out_group: list[int] = []
    out_value: list[float] = []
    for g in range(m):
        rows = usable & (group_of_row == g)
        periods, bands = period_quantiles(arrays.time_index, y, (0.25, 0.5, 0.75), rows)
        positions.append(periods)
        q1s.append(bands[:, 0])
        medians.append(bands[:, 1])
        q3s.append(bands[:, 2])
        values = y[rows & ~np.isnan(y)]
        n_obs[g] = values.size
        n_units[g] = np.unique(arrays.unit_of_row[rows & ~np.isnan(y)]).size
        if values.size:
            a, b, c = np.percentile(values, [25, 50, 75])
            reach = WHISKER * (c - a)
            inside = values[(values >= a - reach) & (values <= c + reach)]
            box[g] = (a, b, c, np.min(inside), np.max(inside))
            beyond = values[(values < a - reach) | (values > c + reach)]
            out_group += [g] * beyond.size
            out_value += beyond.tolist()
    return GroupComparisonData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        by=grouping.name,
        labels=tuple(labels),
        pooled=pooled,
        n_obs=n_obs,
        n_units=n_units,
        positions=tuple(positions),
        q1=tuple(q1s),
        median=tuple(medians),
        q3=tuple(q3s),
        box_q1=box[:, 0],
        box_median=box[:, 1],
        box_q3=box[:, 2],
        whisker_low=box[:, 3],
        whisker_high=box[:, 4],
        outlier_group=np.array(out_group, dtype=np.int64),
        outlier_value=np.array(out_value, dtype=np.float64),
    )
