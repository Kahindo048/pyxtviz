"""``pyxtviz.data.time_effects``: the average effect of each period, net of the units.

The *effect of a period* is the mean, over the units observed in it, of the deviation of their
value from the mean of their own unit: ``mean_i (x_it - mean_t' x_it')``.  Removing the unit mean
takes out what makes units different for good, so what is left in a period is what happens to
every unit at once (a shock, a trend, a business cycle).  Units seen once have no deviation and
are left out.  The interval is the normal approximation ``effect ± z * s / sqrt(n)`` of the mean of
the period (``s`` the standard deviation of the deviations of the period).  In an unbalanced panel
the effects are measured against each unit's own observed mean, so they do not add up to zero.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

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
from pyxtviz.data._summaries import period_mean_interval

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["TimeEffectsData", "time_effects"]

register_messages(
    "viz",
    {
        "viz.option.te_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement entre 0 et 1, reçu {level!r}.",
        },
        "viz.option.te_cross_section": {
            "en": "no unit of {name!r} is observed in two periods of the window: there is no "
            "deviation from a unit mean to average.",
            "fr": "aucune unité de {name!r} n'est observée dans deux périodes de la fenêtre : "
            "il n'y a pas d'écart à la moyenne d'une unité à moyenner.",
        },
    },
)


@dataclass(frozen=True)
class TimeEffectsData(Result):
    """What ``time_effects`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each observed period of the window.
    effect
        Mean deviation from the unit mean in each period.
    low, high
        Bounds of the interval of the effect (``NaN`` with fewer than two units).
    n_obs
        Units in each period.
    level
        Coverage of the interval.
    n_units
        Units that contribute (seen at least twice in the window).
    """

    variable: str
    automatic: bool
    positions: IntArray
    effect: FloatArray
    low: FloatArray
    high: FloatArray
    n_obs: IntArray
    level: float
    n_units: int

    def to_frame(self) -> pd.DataFrame:
        """Return the effects as a table.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``effect``, ``low``, ``high`` and ``n_obs``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"effect": self.effect, "low": self.low, "high": self.high, "n_obs": self.n_obs},
            index=pd.Index(self.positions, name="position"),
        )


def time_effects(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    level: float = 0.95,
    time: Any = None,
    lang: Lang | None = None,
) -> TimeEffectsData:
    """Compute the average deviation from the unit mean in each period, with its interval.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TimeEffectsData
        The effect of each period.

    Raises
    ------
    VizError
        If ``level`` is not strictly between 0 and 1, or no unit is observed twice in the window.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if (
        isinstance(level, bool)
        or not isinstance(level, (int, float, np.integer, np.floating))
        or not 0.0 < level < 1.0
    ):
        key = "viz.option.te_level"
        raise VizError(message(key, lang, level=level), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    unit, value, period = arrays.unit_of_row[keep], y[keep], arrays.time_index[keep]
    count = np.bincount(unit, minlength=arrays.n_units)
    mean = np.bincount(unit, weights=value, minlength=arrays.n_units) / np.maximum(count, 1)
    several = count[unit] >= 2
    if not several.any():
        key = "viz.option.te_cross_section"
        raise VizError(message(key, lang, name=name), key=key)
    deviation = (value - mean[unit])[several]
    periods, effect, low, high = period_mean_interval(period[several], deviation, float(level))
    n_obs = np.bincount(np.searchsorted(periods, period[several]), minlength=periods.size)
    return TimeEffectsData(
        variable=name,
        automatic=found.automatic,
        positions=periods,
        effect=effect,
        low=low,
        high=high,
        n_obs=n_obs.astype(np.int64),
        level=float(level),
        n_units=int((count >= 2).sum()),
    )
