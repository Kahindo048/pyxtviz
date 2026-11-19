"""``pyxtviz.data.residual_qq``: are the residuals normal (quantile-quantile, overall and within).

The residuals are a column of the panel (the figure is given the estimator's residuals as a
variable, added with ``PanelData.with_frame``).  Two samples are compared with the normal
distribution:

* ``overall``: the residuals as they are;
* ``within``: the residuals minus the mean of their unit (units seen once have a deviation of
  exactly 0 and are left out), which removes what a unit effect would put in the residuals.

Each sample is standardised (mean 0, standard deviation 1, ``ddof=1``) and its order statistics are
set against the quantiles of the standard normal at Blom's plotting positions
``(i - 3/8) / (n + 1/4)``: a normal sample lies on the line ``y = x``.  Beyond ``MAX_POINTS``
residuals the plot keeps the ``TAIL`` smallest and the ``TAIL`` largest and a regular selection of
the others, so that the tails, where non-normality shows, are always complete.  Each panel also
holds the skewness, the excess kurtosis and the Jarque-Bera test of ``pyxtpanel``
(``run_test("jarque_bera", ...)``).
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel import run_test
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import TimeWindow, resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "MAX_POINTS",
    "MIN_RESIDUALS",
    "TAIL",
    "QqPanel",
    "ResidualQqData",
    "qq_panel",
    "residual_qq",
]

#: Points drawn per panel at most (a larger sample is thinned in its middle).
MAX_POINTS: Final = 1_500

#: Order statistics kept at each end when a sample is thinned.
TAIL: Final = 100

#: Fewest residuals a quantile plot is made of.
MIN_RESIDUALS: Final = 8

register_messages(
    "viz",
    {
        "viz.option.rqq_few": {
            "en": "the {part} residuals of {name!r} are {n}: a quantile plot needs at least "
            "{minimum} values that are not missing.",
            "fr": "les résidus {part} de « {name} » sont au nombre de {n} : un graphique "
            "quantile-quantile demande au moins {minimum} valeurs non manquantes.",
        },
        "viz.option.rqq_constant": {
            "en": "the {part} residuals of {name!r} are all equal: nothing to compare with the "
            "normal distribution.",
            "fr": "les résidus {part} de « {name} » sont tous égaux : rien à comparer à la loi "
            "normale.",
        },
        "viz.option.rqq_part_overall": {"en": "overall", "fr": "globaux"},
        "viz.option.rqq_part_within": {"en": "within-unit", "fr": "intra-unité"},
    },
)


@dataclass(frozen=True)
class QqPanel:
    """One quantile-quantile plot.

    Attributes
    ----------
    kind
        ``"overall"`` or ``"within"``.
    theoretical
        Quantiles of the standard normal at the plotting positions of the points drawn.
    sample
        The standardised order statistics at those positions.
    n
        Residuals in the sample (all of them, not only the points drawn).
    n_units
        Units that contribute to it.
    sd
        Standard deviation of the sample before it was standardised (``ddof=1``).
    skewness, excess_kurtosis
        Moments of the sample (``m3 / m2 ** 1.5`` and ``m4 / m2 ** 2 - 3``, ``m_k`` the central
        moments with divisor ``n``).
    jarque_bera, pvalue
        The Jarque-Bera statistic and its p-value, from ``pyxtpanel``.
    """

    kind: str
    theoretical: FloatArray
    sample: FloatArray
    n: int
    n_units: int
    sd: float
    skewness: float
    excess_kurtosis: float
    jarque_bera: float
    pvalue: float


@dataclass(frozen=True)
class ResidualQqData(Result):
    """What ``residual_qq`` draws.

    Attributes
    ----------
    variable
        Name of the column of residuals.
    overall, within
        The two quantile-quantile plots.
    window
        The part of the calendar used.
    """

    variable: str
    overall: QqPanel
    within: QqPanel
    window: TimeWindow

    @property
    def panels(self) -> tuple[QqPanel, QqPanel]:
        """The two plots, in the order drawn."""
        return self.overall, self.within

    def to_frame(self) -> pd.DataFrame:
        """Return the points drawn.

        Returns
        -------
        pandas.DataFrame
            One row per point: ``kind`` (``"overall"`` or ``"within"``), ``theoretical`` and
            ``sample``.
        """
        import pandas as pd

        return pd.concat(
            [
                pd.DataFrame({"kind": p.kind, "theoretical": p.theoretical, "sample": p.sample})
                for p in self.panels
            ],
            ignore_index=True,
        )


def _ranks(n: int) -> np.ndarray:
    """Return the order statistics to draw: all up to ``MAX_POINTS``, else the tails and a grid."""
    if n <= MAX_POINTS:
        return np.arange(n)
    middle = np.linspace(TAIL, n - TAIL - 1, MAX_POINTS - 2 * TAIL).round().astype(np.int64)
    return np.unique(np.concatenate([np.arange(TAIL), middle, np.arange(n - TAIL, n)]))


def qq_panel(
    kind: str,
    values: FloatArray,
    n_units: int,
    name: str,
    lang: Lang | None,
    *,
    few_key: str = "viz.option.rqq_few",
    constant_key: str = "viz.option.rqq_constant",
    part: str | None = None,
) -> QqPanel:
    """Build one quantile-quantile plot from a sample.

    Parameters
    ----------
    kind
        Name of the plot (``"overall"``, ``"within"``, ``"between"``...).
    values
        The sample (no ``NaN``).
    n_units
        Units that contribute to it.
    name
        Name of the variable, for the errors.
    lang
        ``"en"`` or ``"fr"``: language of the errors.
    few_key, constant_key
        Keys of the messages of the two errors (a sample of fewer than ``MIN_RESIDUALS`` values,
        a constant sample); they take ``part``, ``name``, ``n`` and ``minimum``.
    part
        Word that names the sample in the errors (default: the message
        ``viz.option.rqq_part_<kind>``).

    Returns
    -------
    QqPanel
        The plot.

    Raises
    ------
    VizError
        If the sample has fewer than :data:`MIN_RESIDUALS` values or is constant.
    """
    part = part if part is not None else message(f"viz.option.rqq_part_{kind}", lang)
    n = int(values.size)
    if n < MIN_RESIDUALS:
        raise VizError(
            message(few_key, lang, part=part, name=name, n=n, minimum=MIN_RESIDUALS), key=few_key
        )
    centred = values - values.mean()
    second = float(np.mean(centred**2))
    if second <= (1e-12 * max(float(np.max(np.abs(values))), 1e-300)) ** 2:
        raise VizError(message(constant_key, lang, part=part, name=name), key=constant_key)
    sd = float(np.sqrt(second * n / (n - 1)))
    ordered = np.sort(centred) / sd
    keep = _ranks(n)
    inverse = NormalDist().inv_cdf
    theoretical = np.array([inverse((i + 1 - 0.375) / (n + 0.25)) for i in keep])
    test = run_test("jarque_bera", values)
    return QqPanel(
        kind=kind,
        theoretical=theoretical,
        sample=ordered[keep],
        n=n,
        n_units=n_units,
        sd=sd,
        skewness=float(np.mean(centred**3) / second**1.5),
        excess_kurtosis=float(np.mean(centred**4) / second**2 - 3.0),
        jarque_bera=float(test.statistic),
        pvalue=float(test.pvalue),
    )


def residual_qq(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> ResidualQqData:
    """Compare the residuals and their within-unit deviations with the normal distribution.

    Parameters
    ----------
    panel
        The declared panel, with a column that holds the residuals.
    variable
        The column of residuals (a column or a Stata-style term); required.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ResidualQqData
        The two plots and the figures that go with them.

    Raises
    ------
    VizError
        If no column is named, fewer than :data:`MIN_RESIDUALS` residuals (overall, or within
        units) are available, or a sample is constant.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, required=("variable",), lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    values = y[keep]
    unit = arrays.unit_of_row[keep]
    overall = qq_panel("overall", values, int(np.unique(unit).size), name, lang)
    count = np.bincount(unit, minlength=arrays.n_units)
    mean = np.bincount(unit, weights=values, minlength=arrays.n_units) / np.maximum(count, 1)
    several = count[unit] >= 2  # a unit seen once has a deviation of exactly 0
    deviation = (values - mean[unit])[several]
    within = qq_panel("within", deviation, int((count >= 2).sum()), name, lang)
    return ResidualQqData(variable=name, overall=overall, within=within, window=window)
