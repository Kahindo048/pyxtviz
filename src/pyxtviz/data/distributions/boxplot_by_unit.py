"""``pyxtviz.data.boxplot_by_unit``: the distribution of a variable inside each unit.

For each unit drawn, the usual box-and-whisker numbers of the values of its own observations: the
quartiles (linear interpolation, as ``numpy``), the whiskers (the most extreme values within 1.5
times the interquartile range of the box, as ``matplotlib``'s ``boxplot``) and the values beyond
the whiskers.  The units are put in order of their median, the highest first.  A unit with no value
in the window is left out.  ``pooled_median`` is the median of all the values of the panel in the
window, to see which units are above or below the rest.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data._common import (
    UnitSelection,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "WHISKER", "BoxplotByUnitData", "boxplot_by_unit"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 30

#: Reach of the whiskers, in interquartile ranges beyond the box.
WHISKER: Final = 1.5


@dataclass(frozen=True)
class BoxplotByUnitData(Result):
    """What ``boxplot_by_unit`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units drawn (see :class:`pyxtviz.data._common.UnitSelection`); ``codes`` are those
        chosen, ``order`` below is what is drawn.
    order
        Unit codes in the order drawn, top to bottom (highest median first), the units that have
        at least one value only.
    labels
        Identifier of the unit of each row of the figure.
    n_obs
        Values of each unit.
    q1, median, q3
        Quartiles of each unit.
    whisker_low, whisker_high
        Ends of the whiskers of each unit.
    outlier_row, outlier_value
        The values beyond the whiskers: the row of the figure (index into ``order``) and the value.
    pooled_median
        Median of all the values of the panel in the window.
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    order: IntArray
    labels: np.ndarray
    n_obs: IntArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    whisker_low: FloatArray
    whisker_high: FloatArray
    outlier_row: IntArray
    outlier_value: FloatArray
    pooled_median: float

    def to_frame(self) -> pd.DataFrame:
        """Return the numbers of each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``), in the order drawn: ``n_obs``, ``q1``, ``median``,
            ``q3``, ``whisker_low``, ``whisker_high`` and ``n_outliers``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "q1": self.q1,
                "median": self.median,
                "q3": self.q3,
                "whisker_low": self.whisker_low,
                "whisker_high": self.whisker_high,
                "n_outliers": np.bincount(self.outlier_row, minlength=self.order.size),
            },
            index=pd.Index(self.labels, name="unit"),
        )


def boxplot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> BoxplotByUnitData:
    """Compute the box-and-whisker numbers of a variable for each unit drawn.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    BoxplotByUnitData
        The numbers behind the figure.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    y = np.where(window.mask, arrays.values[:, 0], np.nan)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=y,
        lang=lang,
    )
    rows: list[tuple[int, FloatArray, float]] = []
    for code in selection.codes.tolist():
        part = y[int(arrays.offsets[code]) : int(arrays.offsets[code + 1])]
        part = part[~np.isnan(part)]
        if part.size:
            rows.append((int(code), part, float(np.median(part))))
    if not rows:
        key = "viz.option.variable_empty"
        raise VizError(message(key, lang, name=found.names("variable")[0]), key=key)
    rows.sort(key=lambda r: -r[2])  # the highest median first; ties keep the order of the units
    n = len(rows)
    q1, median, q3 = np.empty(n), np.empty(n), np.empty(n)
    low, high = np.empty(n), np.empty(n)
    out_row: list[int] = []
    out_value: list[float] = []
    for i, (_, part, _) in enumerate(rows):
        q1[i], median[i], q3[i] = np.percentile(part, [25, 50, 75])
        reach = WHISKER * (q3[i] - q1[i])
        inside = part[(part >= q1[i] - reach) & (part <= q3[i] + reach)]
        low[i], high[i] = np.min(inside), np.max(inside)
        beyond = part[(part < q1[i] - reach) | (part > q3[i] + reach)]
        out_row += [i] * beyond.size
        out_value += beyond.tolist()
    pooled = y[~np.isnan(y)]
    order = np.array([r[0] for r in rows], dtype=np.int64)
    return BoxplotByUnitData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        selection=selection,
        order=order,
        labels=arrays.unit_labels[order],
        n_obs=np.array([r[1].size for r in rows], dtype=np.int64),
        q1=q1,
        median=median,
        q3=q3,
        whisker_low=low,
        whisker_high=high,
        outlier_row=np.array(out_row, dtype=np.int64),
        outlier_value=np.array(out_value, dtype=np.float64),
        pooled_median=float(np.median(pooled)) if pooled.size else float("nan"),
    )
