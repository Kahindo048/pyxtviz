"""``pyxtviz.data.acf_by_unit``: the autocorrelation of a variable, overall and unit by unit.

The autocorrelation at lag ``k`` of the deviations from the unit mean (what a unit effect leaves),
over the pairs of rows of the same unit that are ``k`` calendar periods apart (a hole is not skipped
over):

* ``overall``: the Pearson correlation of the pairs ``(d_t, d_{t-k})`` of all the units together,
  the quantity of ``pyxtpanel.PanelData.autocorr`` (its ``rho``);
* one line per unit drawn: the classical autocorrelation of that unit alone,
  ``sum(d_t d_{t-k}) / sum(d_t^2)`` over its rows (``NaN`` where the unit has no pair or no
  variation).

The band ``±z / sqrt(n)`` is that of a zero autocorrelation for ``n`` independent pairs; the
deviations of one unit are not independent of its mean, so it is a guide, not a test.
"""

from __future__ import annotations

from collections.abc import Sequence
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
from pyxtviz.data._common import (
    UnitSelection,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "MAX_LAG", "AcfByUnitData", "acf_by_unit"]

#: Largest ``max_lag`` accepted.
MAX_LAG: Final = 40

#: Units whose own autocorrelation is drawn when the call does not say.
DEFAULT_SAMPLE: Final = 30

register_messages(
    "viz",
    {
        "viz.option.acf_max_lag": {
            "en": "max_lag={max_lag!r}: give a whole number of periods from 1 to {limit}.",
            "fr": "max_lag={max_lag!r} : donnez un nombre entier de périodes de 1 à {limit}.",
        },
        "viz.option.acf_none": {
            "en": "no pair of rows of the same unit, {k} periods apart or less, has {name!r} "
            "observed: there is no autocorrelation to draw.",
            "fr": "aucune paire de lignes d'une même unité, distantes de {k} périodes au plus, "
            "n'a {name!r} observée : il n'y a pas d'autocorrélation à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class AcfByUnitData(Result):
    """What ``acf_by_unit`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    lags
        The lags, from 1 to ``max_lag``.
    overall
        Overall autocorrelation of the deviations at each lag.
    n
        Pairs behind the overall autocorrelation at each lag.
    band
        Half-width ``z / sqrt(n)`` of the band of a zero autocorrelation at each lag.
    selection
        The units drawn and how they were chosen.
    labels
        Identifier of each unit drawn.
    by_unit
        ``(n_drawn, n_lags)`` autocorrelation of each unit drawn.
    """

    variable: str
    automatic: bool
    lags: IntArray
    overall: FloatArray
    n: IntArray
    band: FloatArray
    selection: UnitSelection
    labels: np.ndarray
    by_unit: FloatArray

    def to_frame(self) -> pd.DataFrame:
        """Return the overall autocorrelation by lag.

        Returns
        -------
        pandas.DataFrame
            One row per lag (index ``lag``): ``rho``, ``n`` and ``band``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"rho": self.overall, "n": self.n, "band": self.band},
            index=pd.Index(self.lags, name="lag"),
        )


def acf_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> AcfByUnitData:
    """Compute the autocorrelation of the deviations from the unit mean, overall and by unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    max_lag
        Largest lag, from 1 to 40 (default 8).
    units, sample, seed, highlight
        The units whose own autocorrelation is drawn (see
        :func:`pyxtviz.data._common.select_units`); by default a reproducible sample of
        :data:`DEFAULT_SAMPLE`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    AcfByUnitData
        The autocorrelations.

    Raises
    ------
    VizError
        If ``max_lag`` is not a whole number from 1 to 40, or no pair can be formed.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if (
        isinstance(max_lag, bool)
        or not isinstance(max_lag, (int, np.integer))
        or not 1 <= max_lag <= MAX_LAG
    ):
        key = "viz.option.acf_max_lag"
        raise VizError(message(key, lang, max_lag=max_lag, limit=MAX_LAG), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    x = np.where(window.mask, arrays.values[:, 0], np.nan)
    unit = arrays.unit_of_row
    seen = ~np.isnan(x)
    count = np.bincount(unit[seen], minlength=arrays.n_units)
    mean = np.bincount(unit[seen], weights=x[seen], minlength=arrays.n_units) / np.maximum(count, 1)
    d = x - mean[unit]
    variance_unit = np.bincount(unit[seen], weights=d[seen] ** 2, minlength=arrays.n_units)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=x,
        lang=lang,
    )
    drawn = selection.codes
    lags = np.arange(1, max_lag + 1, dtype=np.int64)
    overall, n = np.full(lags.size, np.nan), np.zeros(lags.size, dtype=np.int64)
    by_unit = np.full((drawn.size, lags.size), np.nan)
    row_of_unit = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_unit[drawn] = np.arange(drawn.size)
    rows = np.arange(arrays.n_obs)
    for i, k in enumerate(lags.tolist()):
        partner = arrays.lag_index(k)
        ok = (partner >= 0) & seen
        ok[ok] &= seen[partner[ok]]
        later, earlier = rows[ok], partner[ok]
        products = d[later] * d[earlier]
        n[i] = later.size
        if later.size > 2:
            da, db = d[later] - d[later].mean(), d[earlier] - d[earlier].mean()
            denominator = float(np.sqrt(np.sum(da * da) * np.sum(db * db)))
            if denominator > 0:
                overall[i] = float(np.sum(da * db) / denominator)
        sums = np.bincount(unit[later], weights=products, minlength=arrays.n_units)
        with np.errstate(invalid="ignore", divide="ignore"):
            rho = np.where(variance_unit > 0, sums / variance_unit, np.nan)
        has_pair = np.bincount(unit[later], minlength=arrays.n_units) > 0
        by_unit[:, i] = np.where(has_pair, rho, np.nan)[drawn]
    if not (n > 0).any():
        key = "viz.option.acf_none"
        raise VizError(message(key, lang, name=name, k=int(max_lag)), key=key)
    z = NormalDist().inv_cdf(0.975)
    band = np.where(n > 0, z / np.sqrt(np.maximum(n, 1)), np.nan)
    return AcfByUnitData(
        variable=name,
        automatic=found.automatic,
        lags=lags,
        overall=overall,
        n=n,
        band=band,
        selection=selection,
        labels=arrays.unit_labels[drawn],
        by_unit=by_unit,
    )
