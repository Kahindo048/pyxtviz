"""``pyxtviz.data.lag_scatter``: how a variable relates to its own past, overall and within units.

The pairs ``(x_{t-k}, x_t)`` of each unit, where both periods are observed (a gap in the calendar
removes the pair instead of pairing distant observations: the lag is the one of the term ``L<k>.x``
of ``pyxtpanel``).  *Overall*, the pairs are the observations as they are; *within*, each value is
shifted by the mean of its unit, ``w_it = x_it - mean_i``, the deviations of
``PanelData.autocorr`` of ``pyxtpanel``, whose correlation at lag ``k`` is the one reported here.
The slope of each line is a measure of persistence; it is a description, not an estimate of a
dynamic model (the within slope is the biased "Nickell" one).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._correlations import pearson
from pyxtviz.data._results import Result
from pyxtviz.data.relations.scatter import ScatterPart

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_LAG", "LagScatterData", "check_lag", "lag_scatter"]

#: The longest lag accepted (a lag this long leaves few pairs in most panels).
MAX_LAG: Final = 50

register_messages(
    "viz",
    {
        "viz.option.lag": {
            "en": "lag must be a whole number from 1 to {limit}, got {lag!r}.",
            "fr": "lag doit être un entier de 1 à {limit}, reçu {lag!r}.",
        },
        "viz.option.lag_no_pairs": {
            "en": "no unit is observed in two periods {lag} apart, so there is no pair to draw.",
            "fr": "aucune unité n'est observée à deux périodes distantes de {lag} : il n'y a "
            "aucune paire à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class LagScatterData(Result):
    """What ``lag_scatter`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    lag
        The lag in calendar periods.
    overall
        The pairs as they are: ``x`` is the value ``lag`` periods earlier, ``y`` the value now,
        with the least-squares line of ``y`` on ``x``.
    within
        The same pairs after removing each unit's mean.
    rho_overall, rho_within
        Correlation of each set of pairs (``NaN`` when undefined).
    """

    variable: str
    automatic: bool
    lag: int
    overall: ScatterPart
    within: ScatterPart
    rho_overall: float
    rho_within: float

    @property
    def n_pairs(self) -> int:
        """Number of pairs ``(x_{t-k}, x_t)``."""
        return int(self.overall.x.size)

    def to_frame(self) -> pd.DataFrame:
        """Return the pairs of both panels in long form.

        Returns
        -------
        pandas.DataFrame
            Columns ``part`` (``"overall"`` or ``"within"``), ``earlier`` and ``now``.
        """
        import pandas as pd

        parts = {"overall": self.overall, "within": self.within}
        return pd.DataFrame(
            {
                "part": [name for name, p in parts.items() for _ in range(p.x.size)],
                "earlier": np.concatenate([p.x for p in parts.values()]),
                "now": np.concatenate([p.y for p in parts.values()]),
            }
        )


def check_lag(lag: Any, lang: Lang | None) -> int:
    """Check the argument ``lag`` and return it as an integer.

    Parameters
    ----------
    lag
        Should be a whole number from 1 to :data:`MAX_LAG`.
    lang
        Language of the error.

    Returns
    -------
    int
        The lag.

    Raises
    ------
    VizError
        If ``lag`` is not a whole number in that range (a boolean is not).
    """
    if (
        isinstance(lag, bool)
        or not isinstance(lag, (int, np.integer))
        or not 1 <= int(lag) <= MAX_LAG
    ):
        key = "viz.option.lag"
        raise VizError(message(key, lang, lag=lag, limit=MAX_LAG), key=key)
    return int(lag)


def _fit(x: np.ndarray, y: np.ndarray) -> ScatterPart:
    if x.size > 1 and float(np.ptp(x)) > 0:
        slope, intercept = (float(v) for v in np.polyfit(x, y, 1))
    else:
        slope, intercept = float("nan"), float("nan")
    return ScatterPart(x, y, slope, intercept)


def lag_scatter(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lag: int = 1,
    lang: Lang | None = None,
) -> LagScatterData:
    """Compute the pairs of a variable and its lag, overall and within units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    lag
        The lag in calendar periods, from 1 to :data:`MAX_LAG` (default 1).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    LagScatterData
        The pairs, their lines and correlations.

    Raises
    ------
    VizError
        If ``lag`` is invalid or no unit is observed in two periods ``lag`` apart.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    k = check_lag(lag, lang)
    named = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    name = named.names("variable")[0]
    found = resolve_variables(panel, x=name, y=f"L{k}.{name}", lang=lang)
    arrays = found.arrays
    now, earlier = found.values("x")[:, 0], found.values("y")[:, 0]
    both = ~np.isnan(now) & ~np.isnan(earlier)
    if not both.any():
        key = "viz.option.lag_no_pairs"
        raise VizError(message(key, lang, lag=k), key=key)
    unit = arrays.unit_of_row
    seen = ~np.isnan(now)
    size = np.bincount(unit[seen], minlength=arrays.n_units)
    mean = np.bincount(unit[seen], weights=now[seen], minlength=arrays.n_units) / np.maximum(
        size, 1
    )
    shift = mean[unit]
    overall = _fit(earlier[both], now[both])
    within = _fit(earlier[both] - shift[both], now[both] - shift[both])
    return LagScatterData(
        variable=name,
        automatic=named.automatic,
        lag=k,
        overall=overall,
        within=within,
        rho_overall=pearson(overall.x, overall.y),
        rho_within=pearson(within.x, within.y),
    )
