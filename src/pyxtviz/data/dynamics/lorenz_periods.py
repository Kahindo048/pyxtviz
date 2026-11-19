"""``pyxtviz.data.lorenz_periods``: how unequal the units are, in a few periods (Lorenz curves).

In each period, the units are sorted from the smallest to the largest value of the variable; the
*Lorenz curve* gives, for the share ``p`` of the poorest units, the share ``L(p)`` of the total that
they hold.  The diagonal is perfect equality; the farther the curve sags below it, the more unequal
the units.  The *Gini coefficient* is twice the area between the diagonal and the curve, computed
exactly from all the values: ``2 * sum(i * x_(i)) / (n * sum(x)) - (n + 1) / n``, between 0
(equality) and ``(n - 1) / n`` (one unit holds everything).  The variable must not be negative.  At
most ``MAX_PERIODS`` periods (evenly spread over those with at least ``MIN_UNITS`` units) are drawn,
and a curve of more than ``MAX_POINTS`` units is drawn at that many evenly spaced points.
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

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_PERIODS", "MAX_POINTS", "MIN_UNITS", "LorenzPeriodsData", "lorenz_periods"]

#: Periods drawn at most.
MAX_PERIODS: Final = 5

#: Points of a curve at most.
MAX_POINTS: Final = 300

#: Units a period needs to have a curve.
MIN_UNITS: Final = 5

register_messages(
    "viz",
    {
        "viz.option.lor_negative": {
            "en": "the variable {name!r} has {n} negative value(s): a Lorenz curve needs values "
            "that are not negative.",
            "fr": "la variable {name!r} a {n} valeur(s) négative(s) : une courbe de Lorenz demande "
            "des valeurs non négatives.",
        },
        "viz.option.lor_none": {
            "en": "no period has {minimum} units with a positive total of {name!r}: there is no "
            "curve to draw.",
            "fr": "aucune période n'a {minimum} unités avec un total positif de {name!r} : il n'y "
            "a pas de courbe à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class LorenzPeriodsData(Result):
    """What ``lorenz_periods`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period drawn.
    population, share
        For each period, the cumulative share of the units (from the smallest) and of the total.
    gini
        Gini coefficient of each period.
    n
        Units in each period.
    n_periods
        Periods with enough units (before keeping ``MAX_PERIODS``).
    """

    variable: str
    automatic: bool
    positions: IntArray
    population: tuple[FloatArray, ...]
    share: tuple[FloatArray, ...]
    gini: FloatArray
    n: IntArray
    n_periods: int

    def to_frame(self) -> pd.DataFrame:
        """Return the Gini coefficient of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period drawn (index ``position``): ``gini`` and ``n``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"gini": self.gini, "n": self.n}, index=pd.Index(self.positions, name="position")
        )


def lorenz_periods(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> LorenzPeriodsData:
    """Compute the Lorenz curve and the Gini coefficient of a variable in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    LorenzPeriodsData
        The curves and the coefficients.

    Raises
    ------
    VizError
        If the variable has negative values, or no period has enough units with a positive total.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    negative = int((y[keep] < 0).sum())
    if negative:
        key = "viz.option.lor_negative"
        raise VizError(message(key, lang, name=name, n=negative), key=key)
    values, period = y[keep], arrays.time_index[keep]
    periods, code = np.unique(period, return_inverse=True)
    n = np.bincount(code, minlength=periods.size)
    total = np.bincount(code, weights=values, minlength=periods.size)
    enough = np.flatnonzero((n >= MIN_UNITS) & (total > 0))
    if enough.size == 0:
        key = "viz.option.lor_none"
        raise VizError(message(key, lang, minimum=MIN_UNITS, name=name), key=key)
    shown = (
        enough
        if enough.size <= MAX_PERIODS
        else enough[np.round(np.linspace(0, enough.size - 1, MAX_PERIODS)).astype(np.int64)]
    )
    order = np.argsort(code, kind="stable")
    bounds = np.concatenate(([0], np.cumsum(n)))
    ordered = values[order]
    population, share, gini = [], [], []
    for g in shown:
        sample = np.sort(ordered[bounds[g] : bounds[g + 1]])
        m = sample.size
        cumulative = np.concatenate(([0.0], np.cumsum(sample))) / sample.sum()
        rank = np.arange(0, m + 1) / m
        index = np.unique(np.round(np.linspace(0, m, min(m + 1, MAX_POINTS))).astype(np.int64))
        population.append(rank[index])
        share.append(cumulative[index])
        gini.append(
            float(2 * np.sum(np.arange(1, m + 1) * sample) / (m * sample.sum()) - (m + 1) / m)
        )
    return LorenzPeriodsData(
        variable=name,
        automatic=found.automatic,
        positions=periods[shown].astype(np.int64),
        population=tuple(population),
        share=tuple(share),
        gini=np.array(gini),
        n=n[shown].astype(np.int64),
        n_periods=int(enough.size),
    )
