"""``pyxtviz.data.slope_estimates``: the slope of each unit with its interval.

For every unit with at least ``MIN_OBS`` rows where ``x`` and ``y`` are observed and an ``x`` that
varies, the least-squares slope of ``y`` on ``x`` over its own rows, with its ordinary standard
error and a ``level`` interval from the Student ``t`` with ``n_i - 2`` degrees of freedom.  The
*common slope* is the within slope of the panel (the slope of the deviations from the unit means,
which is what a fixed-effects regression with a common slope estimates).  A unit is said to
*differ* when its interval does not contain the common slope.  This is a description: the
intervals are marginal (each unit alone), not corrected for the number of units compared, and the
test of equal slopes of ``pyxtpanel`` (``slope_heterogeneity``) is another question.
"""

from __future__ import annotations

from collections.abc import Sequence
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
from scipy.stats import t as student

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, resolve_time, resolve_variables, select_units
from pyxtviz.data._results import Result
from pyxtviz.data._slopes import MIN_OBS, unit_lines

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "MIN_OBS", "SlopeEstimatesData", "slope_estimates"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 40

register_messages(
    "viz",
    {
        "viz.option.se_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement entre 0 et 1, reçu {level!r}.",
        },
        "viz.option.se_few": {
            "en": "only {n} unit(s) have {minimum} rows of {x!r} and {y!r} with some variation of "
            "{x!r}: at least 3 are needed.",
            "fr": "seule(s) {n} unité(s) ont {minimum} lignes de {x!r} et {y!r} avec une variation "
            "de {x!r} : il en faut au moins 3.",
        },
    },
)


@dataclass(frozen=True)
class SlopeEstimatesData(Result):
    """What ``slope_estimates`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    selection
        The units drawn and how they were chosen.
    codes, labels
        Code and identifier of each unit drawn, sorted by slope (the largest first).
    slope, std_error, low, high
        The slope of each unit drawn, its standard error and its interval.
    n
        Rows behind each slope.
    common
        The within slope of the panel.
    level
        Coverage of the intervals.
    n_estimated, n_total
        Units that have a slope, and units of the panel.
    n_differ
        Units (among all that have a slope) whose interval does not contain the common slope.
    """

    x_name: str
    y_name: str
    selection: UnitSelection
    codes: IntArray
    labels: np.ndarray
    slope: FloatArray
    std_error: FloatArray
    low: FloatArray
    high: FloatArray
    n: IntArray
    common: float
    level: float
    n_estimated: int
    n_total: int
    n_differ: int

    @property
    def differs(self) -> np.ndarray:
        """Whether the interval of each unit drawn excludes the common slope."""
        out: np.ndarray = (self.low > self.common) | (self.high < self.common)
        return out

    def to_frame(self) -> pd.DataFrame:
        """Return the slope of each unit drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``slope``, ``std_error``, ``low``, ``high``, ``n``
            and ``differs``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "slope": self.slope,
                "std_error": self.std_error,
                "low": self.low,
                "high": self.high,
                "n": self.n,
                "differs": self.differs,
            },
            index=pd.Index(self.labels, name="unit"),
        )


def slope_estimates(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    level: float = 0.95,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> SlopeEstimatesData:
    """Estimate the slope of ``y`` on ``x`` in each unit, with an interval.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE` among the units that have a slope.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SlopeEstimatesData
        The slope of each unit drawn and the common slope.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or fewer than 3 units have a slope.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if (
        isinstance(level, bool)
        or not isinstance(level, (int, float, np.integer, np.floating))
        or not 0.0 < level < 1.0
    ):
        key = "viz.option.se_level"
        raise VizError(message(key, lang, level=level), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs = np.where(window.mask, found.values("x")[:, 0], np.nan)
    ys = np.where(window.mask, found.values("y")[:, 0], np.nan)
    names = (found.names("x")[0], found.names("y")[0])
    fits = unit_lines(xs, ys, arrays.unit_of_row, arrays.n_units)
    ok = fits.valid & (fits.n >= 3)
    if int(ok.sum()) < 3:
        key = "viz.option.se_few"
        raise VizError(
            message(key, lang, n=int(ok.sum()), minimum=MIN_OBS, x=names[0], y=names[1]), key=key
        )
    both = ~np.isnan(xs) & ~np.isnan(ys)
    unit = arrays.unit_of_row[both]
    fitted = fits.intercept[unit] + fits.slope[unit] * xs[both]
    residual = np.where(np.isfinite(fitted), ys[both] - fitted, 0.0)
    rss = np.bincount(unit, weights=residual**2, minlength=arrays.n_units)
    df = fits.n - 2
    with np.errstate(invalid="ignore", divide="ignore"):
        se = np.where(
            ok, np.sqrt(rss / np.maximum(df, 1) / np.where(fits.sxx > 0, fits.sxx, np.nan)), np.nan
        )
    crit = np.where(ok, student.ppf(0.5 + level / 2, np.maximum(df, 1)), np.nan)
    low, high = fits.slope - crit * se, fits.slope + crit * se
    usable = fits.n >= 2
    common = float(np.sum(fits.sxy[usable]) / np.sum(fits.sxx[usable]))
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(both, ys, np.nan),
        eligible=ok,
        lang=lang,
    )
    codes = selection.codes[ok[selection.codes]]
    codes = codes[np.argsort(-fits.slope[codes], kind="stable")]
    differ_all = ok & ((low > common) | (high < common))
    return SlopeEstimatesData(
        x_name=names[0],
        y_name=names[1],
        selection=selection,
        codes=codes.astype(np.int64),
        labels=arrays.unit_labels[codes],
        slope=fits.slope[codes],
        std_error=se[codes],
        low=low[codes],
        high=high[codes],
        n=fits.n[codes],
        common=common,
        level=float(level),
        n_estimated=int(ok.sum()),
        n_total=arrays.n_units,
        n_differ=int(differ_all.sum()),
    )
