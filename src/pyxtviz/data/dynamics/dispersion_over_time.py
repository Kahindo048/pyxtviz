"""``pyxtviz.data.dispersion_over_time``: does the spread between the units grow or shrink.

In each period, the dispersion of the variable across the units observed in it, by one of three
measures:

* ``"sd"``: the standard deviation (``ddof=1``);
* ``"cv"``: the coefficient of variation, the standard deviation over the mean (the mean must be
  positive);
* ``"log_sd"``: the standard deviation of the logarithm (all the values must be positive): the
  measure of *sigma convergence* in the growth literature.

A falling line is convergence (the units become more alike), a rising one divergence.  The least
squares line through the periods is given as a summary of the direction.  A period needs
``MIN_UNITS`` units.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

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

__all__ = ["MEASURES", "MIN_UNITS", "DispersionOverTimeData", "dispersion_over_time"]

#: The values of ``measure``.
MEASURES: Final = ("sd", "cv", "log_sd")

#: Units a period needs to have a dispersion.
MIN_UNITS: Final = 3

register_messages(
    "viz",
    {
        "viz.option.dot_measure": {
            "en": "measure must be 'sd', 'cv' or 'log_sd', got {measure!r}.",
            "fr": "measure doit valoir 'sd', 'cv' ou 'log_sd', reçu {measure!r}.",
        },
        "viz.option.dot_positive": {
            "en": "measure={measure!r} needs a strictly positive variable, but {name!r} has "
            "{n} value(s) that are not.",
            "fr": "measure={measure!r} demande une variable strictement positive, mais {name!r} "
            "a {n} valeur(s) qui ne le sont pas.",
        },
        "viz.option.dot_none": {
            "en": "no period has {minimum} units with a value of {name!r}: there is no dispersion "
            "to draw.",
            "fr": "aucune période n'a {minimum} unités avec une valeur de {name!r} : il n'y a pas "
            "de dispersion à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class DispersionOverTimeData(Result):
    """What ``dispersion_over_time`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    measure
        The measure of dispersion (one of :data:`MEASURES`).
    positions
        Calendar position of each period with at least ``MIN_UNITS`` units.
    dispersion
        The dispersion in each period.
    n
        Units in each period.
    slope, intercept
        Least-squares line through the dispersion (per calendar period; ``NaN`` with one period).
    change
        ``(last - first) / first``: the relative change of the dispersion between the first and the
        last period drawn.
    """

    variable: str
    automatic: bool
    measure: str
    positions: IntArray
    dispersion: FloatArray
    n: IntArray
    slope: float
    intercept: float
    change: float

    def to_frame(self) -> pd.DataFrame:
        """Return the dispersion of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``dispersion`` and ``n``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"dispersion": self.dispersion, "n": self.n},
            index=pd.Index(self.positions, name="position"),
        )


def dispersion_over_time(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    measure: Literal["sd", "cv", "log_sd"] = "sd",
    time: Any = None,
    lang: Lang | None = None,
) -> DispersionOverTimeData:
    """Compute the dispersion of a variable across the units in each period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    measure
        ``"sd"`` (default), ``"cv"`` or ``"log_sd"``.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    DispersionOverTimeData
        The dispersion of each period.

    Raises
    ------
    VizError
        If ``measure`` is not one of the three, the variable is not positive where the measure
        needs it, or no period has enough units.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if measure not in MEASURES:
        key = "viz.option.dot_measure"
        raise VizError(message(key, lang, measure=measure), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    values, period = y[keep], arrays.time_index[keep]
    if measure != "sd":
        bad = int((values <= 0).sum()) if measure == "log_sd" else 0
        if bad:
            key = "viz.option.dot_positive"
            raise VizError(message(key, lang, measure=measure, name=name, n=bad), key=key)
    if measure == "log_sd":
        values = np.log(values)
    periods, code = np.unique(period, return_inverse=True)
    n = np.bincount(code, minlength=periods.size)
    safe = np.maximum(n, 1)
    mean = np.bincount(code, weights=values, minlength=periods.size) / safe
    squares = np.bincount(code, weights=(values - mean[code]) ** 2, minlength=periods.size)
    with np.errstate(invalid="ignore", divide="ignore"):
        sd = np.sqrt(squares / np.maximum(n - 1, 1))
    ok = n >= MIN_UNITS
    if not ok.any():
        key = "viz.option.dot_none"
        raise VizError(message(key, lang, minimum=MIN_UNITS, name=name), key=key)
    if measure == "cv":
        if not (mean[ok] > 0).all():
            key = "viz.option.dot_positive"
            raise VizError(
                message(key, lang, measure=measure, name=name, n=int((mean[ok] <= 0).sum())),
                key=key,
            )
        spread = sd / mean
    else:
        spread = sd
    positions, dispersion, count = periods[ok], spread[ok], n[ok]
    if positions.size > 1:
        slope, intercept = (float(v) for v in np.polyfit(positions, dispersion, 1))
    else:
        slope = intercept = float("nan")
    change = (
        float((dispersion[-1] - dispersion[0]) / dispersion[0])
        if dispersion.size > 1 and dispersion[0] != 0
        else float("nan")
    )
    return DispersionOverTimeData(
        variable=name,
        automatic=found.automatic,
        measure=str(measure),
        positions=positions.astype(np.int64),
        dispersion=dispersion,
        n=count.astype(np.int64),
        slope=slope,
        intercept=intercept,
        change=change,
    )
