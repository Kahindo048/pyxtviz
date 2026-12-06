"""``pyxtviz.data.corr_over_time``: the correlation of two variables in each period.

In every period, the Pearson correlation of ``x`` and ``y`` across the units observed in it (a
cross-section), with the interval of Fisher's transformation: ``tanh(atanh(r) ± z / sqrt(n - 3))``.
A period needs at least ``MIN_UNITS`` units and some spread in both variables.  The correlation of
all the rows together is given as a reference line; it mixes the periods, so it is not the average
of the correlations of the periods.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist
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

__all__ = ["MIN_UNITS", "CorrOverTimeData", "corr_over_time"]

#: Units a period needs to have a correlation (and an interval: ``n - 3`` must be positive).
MIN_UNITS: Final = 5

register_messages(
    "viz",
    {
        "viz.option.cot_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement entre 0 et 1, reçu {level!r}.",
        },
        "viz.option.cot_none": {
            "en": "no period has {minimum} units with both {x!r} and {y!r} and some variation in "
            "each: there is no correlation to draw.",
            "fr": "aucune période n'a {minimum} unités avec {x!r} et {y!r} et une variation de "
            "chacune : il n'y a pas de corrélation à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class CorrOverTimeData(Result):
    """What ``corr_over_time`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    positions
        Calendar position of each period that has at least one row with both variables.
    r
        Correlation in each period (``NaN`` where it cannot be computed).
    low, high
        Bounds of the interval of each correlation (``NaN`` where ``r`` is).
    n
        Units with both variables in each period.
    overall
        Correlation of all the rows together.
    level
        Coverage of the intervals.
    """

    x_name: str
    y_name: str
    positions: IntArray
    r: FloatArray
    low: FloatArray
    high: FloatArray
    n: IntArray
    overall: float
    level: float

    def to_frame(self) -> pd.DataFrame:
        """Return the correlation of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``r``, ``low``, ``high`` and ``n``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"r": self.r, "low": self.low, "high": self.high, "n": self.n},
            index=pd.Index(self.positions, name="position"),
        )


def corr_over_time(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    level: float = 0.95,
    time: Any = None,
    lang: Lang | None = None,
) -> CorrOverTimeData:
    """Compute the correlation of ``x`` and ``y`` across the units, period by period.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CorrOverTimeData
        The correlation of each period.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or no period can give a correlation.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if (
        isinstance(level, bool)
        or not isinstance(level, (int, float, np.integer, np.floating))
        or not 0.0 < level < 1.0
    ):
        key = "viz.option.cot_level"
        raise VizError(message(key, lang, level=level), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    both = window.mask & ~np.isnan(xs) & ~np.isnan(ys)
    px, py, pt = xs[both], ys[both], arrays.time_index[both]
    periods, code = np.unique(pt, return_inverse=True)
    m = periods.size
    n = np.bincount(code, minlength=m)
    safe = np.maximum(n, 1)
    mean_x = np.bincount(code, weights=px, minlength=m) / safe
    mean_y = np.bincount(code, weights=py, minlength=m) / safe
    dx, dy = px - mean_x[code], py - mean_y[code]
    sxx = np.bincount(code, weights=dx * dx, minlength=m)
    syy = np.bincount(code, weights=dy * dy, minlength=m)
    sxy = np.bincount(code, weights=dx * dy, minlength=m)
    names = (found.names("x")[0], found.names("y")[0])
    ok = (n >= MIN_UNITS) & (sxx > 0) & (syy > 0)
    if not ok.any():
        key = "viz.option.cot_none"
        raise VizError(message(key, lang, minimum=MIN_UNITS, x=names[0], y=names[1]), key=key)
    r = np.full(m, np.nan)
    r[ok] = np.clip(sxy[ok] / np.sqrt(sxx[ok] * syy[ok]), -1.0, 1.0)
    z = NormalDist().inv_cdf(0.5 + level / 2)
    low, high = np.full(m, np.nan), np.full(m, np.nan)
    inside = ok & (np.abs(r) < 1.0)  # atanh is infinite at 1: the interval is the point
    half = z / np.sqrt(np.maximum(n - 3, 1))
    low[inside] = np.tanh(np.arctanh(r[inside]) - half[inside])
    high[inside] = np.tanh(np.arctanh(r[inside]) + half[inside])
    low[ok & ~inside] = r[ok & ~inside]
    high[ok & ~inside] = r[ok & ~inside]
    cx, cy = px - px.mean(), py - py.mean()
    denominator = float(np.sqrt(np.sum(cx * cx) * np.sum(cy * cy)))
    overall = float(np.sum(cx * cy) / denominator) if denominator > 0 else float("nan")
    return CorrOverTimeData(
        x_name=names[0],
        y_name=names[1],
        positions=periods.astype(np.int64),
        r=r,
        low=low,
        high=high,
        n=n.astype(np.int64),
        overall=overall,
        level=float(level),
    )
