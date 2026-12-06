"""``pyxtviz.data.cross_corr``: at which lag does ``x`` anticipate ``y``.

For each lag ``k`` from ``-max_lag`` to ``max_lag``, the correlation of ``x`` in a period with ``y``
``k`` periods later (``k < 0``: earlier), taken within each unit, over all the pairs of rows of the
same unit that are ``k`` calendar periods apart and have both values (the calendar is counted, a
hole is not skipped over):

* ``overall``: the Pearson correlation of those pairs;
* ``within``: the same after removing from each variable the mean of its unit (over its observed
  rows in the window), which leaves what happens inside units.

A positive peak at ``k > 0`` says that high values of ``x`` come before high values of ``y``.  The
band is ``±z / sqrt(n)``, the limits of a correlation of 0 for ``n`` independent pairs: the pairs
of a panel are not independent, so the band is a guide to the order of magnitude, not a test.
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

__all__ = ["MAX_LAG", "CrossCorrData", "cross_corr"]

#: Largest ``max_lag`` accepted.
MAX_LAG: Final = 20

register_messages(
    "viz",
    {
        "viz.option.cc_max_lag": {
            "en": "max_lag={max_lag!r}: give a whole number of periods from 1 to {limit}.",
            "fr": "max_lag={max_lag!r} : donnez un nombre entier de périodes de 1 à {limit}.",
        },
        "viz.option.cc_none": {
            "en": "no pair of rows of the same unit, {k} periods apart or less, has both {x!r} and "
            "{y!r}: there is no cross-correlation to draw.",
            "fr": "aucune paire de lignes d'une même unité, distantes de {k} périodes au plus, "
            "n'a à la fois {x!r} et {y!r} : il n'y a pas de corrélation croisée à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class CrossCorrData(Result):
    """What ``cross_corr`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    lags
        The lags, from ``-max_lag`` to ``max_lag``.
    overall, within
        Correlation at each lag, overall and within units (``NaN`` where it cannot be computed).
    n
        Pairs at each lag.
    band
        Half-width of the band of a null correlation at each lag, ``z / sqrt(n)``.
    """

    x_name: str
    y_name: str
    lags: IntArray
    overall: FloatArray
    within: FloatArray
    n: IntArray
    band: FloatArray

    @property
    def best_lag(self) -> int:
        """The lag with the largest absolute within correlation."""
        return int(self.lags[int(np.nanargmax(np.abs(self.within)))])

    def to_frame(self) -> pd.DataFrame:
        """Return the correlations as a table.

        Returns
        -------
        pandas.DataFrame
            One row per lag (index ``lag``): ``overall``, ``within``, ``n`` and ``band``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"overall": self.overall, "within": self.within, "n": self.n, "band": self.band},
            index=pd.Index(self.lags, name="lag"),
        )


def _corr(a: FloatArray, b: FloatArray) -> float:
    if a.size < 3:
        return float("nan")
    da, db = a - a.mean(), b - b.mean()
    denominator = float(np.sqrt(np.sum(da * da) * np.sum(db * db)))
    return float(np.sum(da * db) / denominator) if denominator > 0 else float("nan")


def cross_corr(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    max_lag: int = 4,
    time: Any = None,
    lang: Lang | None = None,
) -> CrossCorrData:
    """Compute the correlation of ``x`` with ``y`` at each lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    max_lag
        Largest lag, from 1 to 20 (default 4); the lags run from ``-max_lag`` to ``max_lag``.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CrossCorrData
        The correlations.

    Raises
    ------
    VizError
        If ``max_lag`` is not a whole number from 1 to 20, or no pair can be formed.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if (
        isinstance(max_lag, bool)
        or not isinstance(max_lag, (int, np.integer))
        or not (1 <= max_lag <= MAX_LAG)
    ):
        key = "viz.option.cc_max_lag"
        raise VizError(message(key, lang, max_lag=max_lag, limit=MAX_LAG), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs = np.where(window.mask, found.values("x")[:, 0], np.nan)
    ys = np.where(window.mask, found.values("y")[:, 0], np.nan)
    unit = arrays.unit_of_row

    def demean(v: FloatArray) -> FloatArray:
        seen = ~np.isnan(v)
        count = np.bincount(unit[seen], minlength=arrays.n_units)
        total = np.bincount(unit[seen], weights=v[seen], minlength=arrays.n_units)
        centred: FloatArray = v - (total / np.maximum(count, 1))[unit]
        return centred

    wx, wy = demean(xs), demean(ys)
    lags = np.arange(-max_lag, max_lag + 1, dtype=np.int64)
    overall, within = np.full(lags.size, np.nan), np.full(lags.size, np.nan)
    n = np.zeros(lags.size, dtype=np.int64)
    rows = np.arange(arrays.n_obs)
    for i, k in enumerate(lags.tolist()):
        if k == 0:
            first, second = rows, rows
        elif k > 0:  # y, k periods after x: row r holds y, its partner k periods earlier holds x
            partner = arrays.lag_index(k)
            keep = partner >= 0
            first, second = partner[keep], rows[keep]
        else:  # y, |k| periods before x: row r holds x, its partner |k| periods earlier holds y
            partner = arrays.lag_index(-k)
            keep = partner >= 0
            first, second = rows[keep], partner[keep]
        ok = ~np.isnan(xs[first]) & ~np.isnan(ys[second])
        first, second = first[ok], second[ok]
        n[i] = first.size
        overall[i] = _corr(xs[first], ys[second])
        within[i] = _corr(wx[first], wy[second])
    if not (n > 0).any():
        key = "viz.option.cc_none"
        raise VizError(
            message(key, lang, k=max_lag, x=found.names("x")[0], y=found.names("y")[0]), key=key
        )
    z = NormalDist().inv_cdf(0.975)
    with np.errstate(divide="ignore"):
        band = np.where(n > 0, z / np.sqrt(np.maximum(n, 1)), np.nan)
    return CrossCorrData(
        x_name=found.names("x")[0],
        y_name=found.names("y")[0],
        lags=lags,
        overall=overall,
        within=within,
        n=n,
        band=band,
    )
