"""``pyxtviz.data.slope_by_unit``: how the slopes of ``y`` on ``x`` differ from unit to unit.

Each unit with at least ``MIN_OBS`` rows where both variables are observed (and an ``x`` that
varies) gets the least-squares slope of its own rows.  This is a description of the units, not a
test or an estimate of a common slope: a spread of slopes is partly noise (a unit of 4 rows has a
very uncertain slope).  The slopes are counted in ``BINS`` equal bins between the 1st and the 99th
percentile; the slopes beyond are counted apart (``n_below``, ``n_above``), so that a few wild
slopes do not squash the histogram.  The pooled slope (all rows together) and the within slope
(deviations from the unit means) are given for comparison.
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
from pyxtviz.data._slopes import MIN_OBS, ols_line, unit_lines

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["BINS", "MIN_OBS", "SlopeByUnitData", "slope_by_unit"]

#: Bins of the histogram.
BINS: Final = 30

register_messages(
    "viz",
    {
        "viz.option.sbu_few": {
            "en": "only {n} unit(s) have {minimum} rows of {x!r} and {y!r} with some variation of "
            "{x!r}: at least 5 are needed to draw the slopes.",
            "fr": "seule(s) {n} unité(s) ont {minimum} lignes de {x!r} et {y!r} avec une "
            "variation de {x!r} : il en faut au moins 5 pour dessiner les pentes.",
        },
    },
)


@dataclass(frozen=True)
class SlopeByUnitData(Result):
    """What ``slope_by_unit`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    slopes
        The slope of each unit that has one, in the order of the units.
    labels
        Identifier of each of those units.
    edges, counts
        Bin edges and counts of the histogram (between the 1st and the 99th percentile).
    n_below, n_above
        Slopes beyond the first and the last edge.
    median
        Median of the slopes.
    pooled, within
        Slope of all the rows together, and of the deviations from the unit means.
    n_units, n_total
        Units with a slope, and units of the panel.
    """

    x_name: str
    y_name: str
    slopes: FloatArray
    labels: np.ndarray
    edges: FloatArray
    counts: IntArray
    n_below: int
    n_above: int
    median: float
    pooled: float
    within: float
    n_units: int
    n_total: int

    @property
    def share_positive(self) -> float:
        """Share of the slopes that are positive."""
        return float(np.mean(self.slopes > 0))

    def to_frame(self) -> pd.DataFrame:
        """Return the slope of each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit with a slope (index ``unit``): ``slope``.
        """
        import pandas as pd

        return pd.DataFrame({"slope": self.slopes}, index=pd.Index(self.labels, name="unit"))


def slope_by_unit(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> SlopeByUnitData:
    """Fit ``y`` on ``x`` in each unit and summarise the slopes.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SlopeByUnitData
        The slopes and their histogram.

    Raises
    ------
    VizError
        If fewer than 5 units have a slope.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs = np.where(window.mask, found.values("x")[:, 0], np.nan)
    ys = np.where(window.mask, found.values("y")[:, 0], np.nan)
    fits = unit_lines(xs, ys, arrays.unit_of_row, arrays.n_units)
    valid = fits.valid
    names = (found.names("x")[0], found.names("y")[0])
    if int(valid.sum()) < 5:
        key = "viz.option.sbu_few"
        raise VizError(
            message(key, lang, n=int(valid.sum()), minimum=MIN_OBS, x=names[0], y=names[1]),
            key=key,
        )
    slopes = fits.slope[valid]
    low, high = np.percentile(slopes, [1, 99])
    if not high > low:
        low, high = float(np.min(slopes)) - 0.5, float(np.max(slopes)) + 0.5
    edges = np.linspace(low, high, BINS + 1)
    inside = (slopes >= low) & (slopes <= high)
    counts, _ = np.histogram(slopes[inside], bins=edges)
    both = ~np.isnan(xs) & ~np.isnan(ys)
    pooled = ols_line(xs[both], ys[both])[0]
    stat = fits  # within slope: sum of the within products over the within sums of squares
    usable = fits.n >= 2
    within = float(np.sum(stat.sxy[usable]) / np.sum(stat.sxx[usable]))
    return SlopeByUnitData(
        x_name=names[0],
        y_name=names[1],
        slopes=slopes,
        labels=arrays.unit_labels[valid],
        edges=edges,
        counts=counts.astype(np.int64),
        n_below=int((slopes < low).sum()),
        n_above=int((slopes > high).sum()),
        median=float(np.median(slopes)),
        pooled=pooled,
        within=within,
        n_units=int(valid.sum()),
        n_total=arrays.n_units,
    )
