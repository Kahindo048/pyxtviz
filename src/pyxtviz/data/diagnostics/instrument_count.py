"""``pyxtviz.data.instrument_count``: how many instruments a dynamic-panel estimator would have.

A GMM estimator of a dynamic panel (Arellano-Bond, with the equation in first differences or in
forward orthogonal deviations) uses the lags of the dependent variable as instruments.  Left as
they come (one column for each period and each lag), their number grows with the square of the
number of periods and can pass the number of units, which weakens the Hansen test of the
over-identifying restrictions (it tends to 1).  *Collapsing* them (one column per lag, summed over
the periods) keeps the count linear in the lags.  This counts both, without estimating anything.

The equations are those of ``PanelData.usable_equations`` of ``pyxtpanel`` (by row: a row is an
equation when the transformation and the lags of the regressors exist).  For each lag ``s`` from the
oldest one allowed (``instrument_lag``: 2 in first differences, 1 in forward orthogonal deviations)
to ``max_lag``, an instrument column exists in a period when some unit has a usable equation there
and observes the variable ``s`` periods before.  The count of a lag limit ``m`` is then the number
of columns of lags up to ``m``: one per period and lag, or one per lag when collapsed; each
exogenous regressor of ``exog`` adds one.  Time dummies, which many programs add, are not counted.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables

if TYPE_CHECKING:
    import pandas as pd

from pyxtviz.data._results import Result

__all__ = ["MAX_LAG", "TRANSFORMS", "InstrumentCountData", "instrument_count"]

#: The most lags counted when the call does not say.
MAX_LAG: Final = 40

#: The transformations of the equation.
TRANSFORMS: Final = ("fd", "fod")

register_messages(
    "viz",
    {
        "viz.option.ic_transform": {
            "en": "transform must be 'fd' or 'fod', got {transform!r}.",
            "fr": "transform doit valoir 'fd' ou 'fod', reçu {transform!r}.",
        },
        "viz.option.ic_lags": {
            "en": "lags={lags!r}: give a whole number of lags from 0 to 10.",
            "fr": "lags={lags!r} : donnez un nombre entier de retards de 0 à 10.",
        },
        "viz.option.ic_max_lag": {
            "en": "max_lag must be a whole number of at least 1, got {max_lag!r}.",
            "fr": "max_lag doit être un entier d'au moins 1, reçu {max_lag!r}.",
        },
        "viz.option.ic_none": {
            "en": "{name!r} has no usable equation with {lags} lag(s) and the transformation "
            "{transform!r}, so there is no instrument to count.",
            "fr": "« {name} » n'a aucune équation utilisable avec {lags} retard(s) et la "
            "transformation « {transform} », il n'y a aucun instrument à compter.",
        },
    },
)


@dataclass(frozen=True)
class InstrumentCountData(Result):
    """What ``instrument_count`` draws.

    Attributes
    ----------
    variable
        The dependent variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    lags, transform, exog
        Lags of the variable among the regressors, the transformation, and the exogenous
        regressors that add an instrument each.
    first_lag
        The oldest lag allowed as an instrument.
    limits
        The lag limits ``m`` counted, from ``first_lag`` to the largest lag with an instrument.
    uncollapsed, collapsed
        Instrument columns for each limit, one per period and lag, or one per lag.
    periods_with
        For each lag ``s`` from ``first_lag`` to the last limit, the periods in which its column
        exists.
    n_units, n_units_usable
        Units of the panel, and units with at least one usable equation.
    n_usable
        Usable equations.
    """

    variable: str
    automatic: bool
    lags: int
    transform: str
    exog: tuple[str, ...]
    first_lag: int
    limits: IntArray
    uncollapsed: IntArray
    collapsed: IntArray
    periods_with: IntArray
    n_units: int
    n_units_usable: int
    n_usable: int

    @property
    def first_limit_above_units(self) -> int | None:
        """The smallest lag limit whose uncollapsed count passes the number of units."""
        above = np.flatnonzero(self.uncollapsed > self.n_units_usable)
        return int(self.limits[above[0]]) if above.size else None

    def to_frame(self) -> pd.DataFrame:
        """Return the counts for each lag limit.

        Returns
        -------
        pandas.DataFrame
            One row per lag limit (index ``max_lag``): ``uncollapsed`` and ``collapsed``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"uncollapsed": self.uncollapsed, "collapsed": self.collapsed},
            index=pd.Index(self.limits, name="max_lag"),
        )


def instrument_count(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    transform: str = "fd",
    exog: Sequence[str] = (),
    max_lag: int | None = None,
    lang: Lang | None = None,
) -> InstrumentCountData:
    """Count the instruments of a dynamic-panel estimator for each limit on the lags used.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        The dependent variable (a column); when omitted, the first numeric variable that changes
        over time.
    lags
        Lags of the variable among the regressors, from 0 to 10 (default 1).
    transform
        ``"fd"`` (first differences, default) or ``"fod"`` (forward orthogonal deviations).
    exog
        Other regressors that must exist after the transformation; each adds one instrument.
    max_lag
        The largest lag limit counted (default: as far as the calendar allows, at most
        :data:`MAX_LAG`).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    InstrumentCountData
        The number of instruments for each lag limit, with and without collapsing.

    Raises
    ------
    VizError
        If ``transform``, ``lags`` or ``max_lag`` is invalid, or no equation is usable.
    DataError
        If a column is not in the panel or is not numeric.
    """
    if transform not in TRANSFORMS:
        key = "viz.option.ic_transform"
        raise VizError(message(key, lang, transform=transform), key=key)
    if isinstance(lags, bool) or not isinstance(lags, (int, np.integer)) or not 0 <= lags <= 10:
        key = "viz.option.ic_lags"
        raise VizError(message(key, lang, lags=lags), key=key)
    if max_lag is not None and (
        isinstance(max_lag, bool) or not isinstance(max_lag, (int, np.integer)) or max_lag < 1
    ):
        key = "viz.option.ic_max_lag"
        raise VizError(message(key, lang, max_lag=max_lag), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    result = panel.usable_equations(  # type: ignore[attr-defined]
        name, lags=int(lags), transform=transform, exog=tuple(exog)
    )
    usable = result.by_row["usable"].to_numpy(dtype=bool)
    first = int(result.instrument_lag)
    if int(usable.sum()) == 0:
        key = "viz.option.ic_none"
        raise VizError(message(key, lang, name=name, lags=int(lags), transform=transform), key=key)
    y = arrays.values[:, 0]
    seen = np.isfinite(y)
    span = int(np.max(arrays.time_index)) - int(np.min(arrays.time_index))
    last = min(span, MAX_LAG if max_lag is None else int(max_lag))
    last = max(last, first)
    periods = np.zeros(last - first + 1, dtype=np.int64)
    for i, s in enumerate(range(first, last + 1)):
        partner = arrays.lag_index(s)
        ok = usable & (partner >= 0)
        ok[ok] &= seen[partner[ok]]
        periods[i] = np.unique(arrays.time_index[ok]).size
    extra = len(tuple(exog))
    present = np.flatnonzero(periods > 0)
    if present.size == 0:
        key = "viz.option.ic_none"
        raise VizError(message(key, lang, name=name, lags=int(lags), transform=transform), key=key)
    top = int(present[-1])  # the limits stop at the last lag that has an instrument
    limits = np.arange(first, first + top + 1, dtype=np.int64)
    uncollapsed = np.cumsum(periods[: top + 1]) + extra
    collapsed = np.cumsum(periods[: top + 1] > 0) + extra
    return InstrumentCountData(
        variable=name,
        automatic=found.automatic,
        lags=int(lags),
        transform=transform,
        exog=tuple(exog),
        first_lag=first,
        limits=limits,
        uncollapsed=uncollapsed.astype(np.int64),
        collapsed=collapsed.astype(np.int64),
        periods_with=periods[: top + 1],
        n_units=int(arrays.n_units),
        n_units_usable=int(result.n_units_usable),
        n_usable=int(usable.sum()),
    )
