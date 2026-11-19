"""``pyxtviz.data.residual_acf``: the autocorrelation of the residuals within the units.

The residuals are a column of the panel (see :mod:`pyxtviz.data.residual_qq`).  Two autocorrelation
functions are computed with :func:`pyxtviz.data.acf_by_unit` (the overall one: the correlation of
the deviations from the unit mean with their lag, over the pairs of rows of one unit that are
``k`` periods apart):

* that of the residuals themselves, which is about 0 at every lag when the errors are independent;
* that of their first differences, where independent errors leave a first autocorrelation of
  **-1/2** (the difference ``u_t - u_{t-1}`` shares ``u_{t-1}`` with ``u_{t-1} - u_{t-2}``) and 0
  beyond.

The idea behind the Wooldridge test (``run_test("wooldridge", ...)`` of ``pyxtpanel``, Stata's
``xtserial``) is applied to the second function: the slope of the first-difference residuals on
their own lag, without a constant, is tested against ``-1/2`` with a covariance clustered by unit
(the small-sample factor of Stata's ``regress, cluster``), as an ``F(1, G - 1)`` test.  Here it is
applied to the **differences of the residuals you give**, whereas the test of ``pyxtpanel`` takes
the residuals of the first-difference regression of a model: the two agree when the residuals given
are those (see :func:`slope_test`, validated against ``pyxtpanel`` on those), and are close for the
within residuals of a fixed-effects fit, but they are not the same test.  It is a diagnostic, not
Stata's ``xtserial``.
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
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result
from pyxtviz.data.dynamics.acf_by_unit import AcfByUnitData, acf_by_unit

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_LAG", "ResidualAcfData", "SlopeTest", "residual_acf", "slope_test"]

#: The most lags drawn.
MAX_LAG: Final = 20

#: Units the autocorrelation of each unit is computed for (only the overall one is kept).
_UNITS_KEPT: Final = 1

register_messages(
    "viz",
    {
        "viz.option.racf_few": {
            "en": "the slope test needs at least 2 units with two consecutive first differences "
            "of {name!r}, found {n}.",
            "fr": "le test de la pente exige au moins 2 unités avec deux différences premières "
            "consécutives de « {name} », trouvé {n}.",
        },
        "viz.option.racf_flat": {
            "en": "the first differences of {name!r} are all zero, so the autocorrelation is not "
            "defined.",
            "fr": "les différences premières de « {name} » sont toutes nulles, l'autocorrélation "
            "n'est pas définie.",
        },
    },
)


@dataclass(frozen=True)
class SlopeTest(Result):
    """The slope of first-difference residuals on their lag, tested against -1/2.

    Attributes
    ----------
    slope
        Least-squares slope of the residual on its lag, without a constant.
    stderr
        Its standard error, clustered by unit.
    statistic, pvalue
        ``F(1, n_units - 1)`` statistic of ``slope = -1/2``, and its p-value.
    n_units, n_pairs
        Units (clusters) and pairs (residual, lagged residual) behind it.
    """

    slope: float
    stderr: float
    statistic: float
    pvalue: float
    n_units: int
    n_pairs: int


def slope_test(residual: FloatArray, previous: IntArray, unit_of_row: IntArray) -> SlopeTest | None:
    """Regress first-difference residuals on their lag and test the slope against -1/2.

    The formula of ``wooldridge`` in ``pyxtpanel`` (``PanelData`` test of Wooldridge, 2002, sec.
    10.4.1; Stata's ``xtserial``): ``F = (b + 1/2)^2 / V`` with ``V`` the cluster-robust variance of
    the slope ``b`` of the residual on its lag, no constant, multiplied by ``G / (G - 1)`` and
    ``(N - 1) / (N - 1)``, on ``F(1, G - 1)``.

    Parameters
    ----------
    residual
        ``(n_obs,)`` first-difference residuals, ``NaN`` where missing.
    previous
        ``(n_obs,)`` row of the previous calendar period in the same unit, ``-1`` if none (see
        ``PanelArrays.lag_index``).
    unit_of_row
        ``(n_obs,)`` unit code of each row.

    Returns
    -------
    SlopeTest or None
        The test, or ``None`` when fewer than 2 units have a pair or the lagged residuals are all
        zero.
    """
    from scipy import stats

    ok = previous >= 0
    ok[ok] &= np.isfinite(residual[previous[ok]])
    ok &= np.isfinite(residual)
    rows = np.flatnonzero(ok)
    y, x, unit = residual[rows], residual[previous[rows]], unit_of_row[rows]
    n = rows.size
    clusters = np.unique(unit)
    g = clusters.size
    sxx = float(x @ x)
    if g < 2 or sxx <= 0:
        return None
    slope = float(x @ y) / sxx
    score = np.bincount(np.searchsorted(clusters, unit), weights=x * (y - slope * x), minlength=g)
    variance = (g / (g - 1)) * ((n - 1) / (n - 1)) * float(score @ score) / sxx**2
    stat = (slope + 0.5) ** 2 / variance if variance > 0 else float("inf")
    return SlopeTest(
        slope=slope,
        stderr=float(np.sqrt(variance)),
        statistic=float(stat),
        pvalue=float(stats.f.sf(stat, 1, g - 1)),
        n_units=int(g),
        n_pairs=int(n),
    )


@dataclass(frozen=True)
class ResidualAcfData(Result):
    """What ``residual_acf`` draws.

    Attributes
    ----------
    variable
        Name of the column of residuals.
    automatic
        Whether the call named no variable and this one was chosen.
    levels, differences
        The overall autocorrelation of the residuals and of their first differences (see
        :class:`pyxtviz.data.acf_by_unit.AcfByUnitData`: lags, ``overall``, ``n``, ``band``).
    test
        The slope test on the first differences.
    """

    variable: str
    automatic: bool
    levels: AcfByUnitData
    differences: AcfByUnitData
    test: SlopeTest

    def to_frame(self) -> pd.DataFrame:
        """Return the two autocorrelation functions.

        Returns
        -------
        pandas.DataFrame
            One row per lag (index ``lag``): ``rho``, ``n`` and ``band`` of the residuals, and
            ``rho_diff``, ``n_diff`` and ``band_diff`` of their first differences.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "rho": self.levels.overall,
                "n": self.levels.n,
                "band": self.levels.band,
                "rho_diff": self.differences.overall,
                "n_diff": self.differences.n,
                "band_diff": self.differences.band,
            },
            index=pd.Index(self.levels.lags, name="lag"),
        )


def residual_acf(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    max_lag: int = 8,
    lang: Lang | None = None,
) -> ResidualAcfData:
    """Compute the autocorrelation of the residuals and of their differences, and the slope test.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals; when omitted, the first numeric variable that changes over time.
    max_lag
        Largest lag, from 1 to :data:`MAX_LAG` (default 8).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ResidualAcfData
        The two autocorrelation functions and the test.

    Raises
    ------
    VizError
        If ``max_lag`` is invalid, no unit has two consecutive observations, or the first
        differences are all zero.
    DataError
        If the column is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    name = found.names("variable")[0]
    kwargs: dict[str, Any] = {"max_lag": max_lag, "sample": _UNITS_KEPT, "lang": lang}
    levels = acf_by_unit(panel, name, **kwargs)
    differences = acf_by_unit(panel, f"D.{name}", **kwargs)
    differenced = panel.term_arrays([f"D.{name}"])
    test = slope_test(differenced.values[:, 0], differenced.lag_index(1), differenced.unit_of_row)
    if test is None:
        n_pairs = int(differences.n[0]) if differences.n.size else 0
        key = "viz.option.racf_few" if n_pairs else "viz.option.racf_flat"
        raise VizError(message(key, lang, name=name, n=n_pairs), key=key)
    return ResidualAcfData(
        variable=name,
        automatic=found.automatic,
        levels=levels,
        differences=differences,
        test=test,
    )
