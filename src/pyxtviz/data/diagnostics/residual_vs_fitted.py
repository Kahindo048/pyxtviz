"""``pyxtviz.data.residual_vs_fitted``: the residuals against the fitted values, in groups.

The fitted values and the residuals are columns of the panel (see :mod:`pyxtviz.data.residual_qq`).
Over the rows where both are observed (in the time window), the fitted values are cut in ``bins``
groups of (nearly) the same number of rows, and each group is summarised by the mean of the fitted
values, the mean of the residuals (with its standard error) and their standard deviation.  Without
structure the means lie around 0 and the standard deviations are alike from one group to the next;
a curve in the means is a missing non-linearity, a standard deviation that grows with the fitted
values is heteroskedasticity.  The groups whose mean differs from 0 by more than 1.96 standard
errors are counted: 20 independent groups without structure would show one on average, so it is a
guide, not a test (the residuals of a unit are not independent of each other).  A cloud of a
million points is kept whole; the figure draws it as one line of markers (see
:func:`pyxtviz.draw.points.draw_cloud`).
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

__all__ = ["BINS", "MIN_PER_BIN", "ResidualVsFittedData", "residual_vs_fitted"]

#: Groups of fitted values when the call does not say.
BINS: Final = 20

#: Rows a group needs at least.
MIN_PER_BIN: Final = 5

register_messages(
    "viz",
    {
        "viz.option.rvf_bins": {
            "en": "bins must be a whole number from 2 to 200, got {bins!r}.",
            "fr": "bins doit être un entier de 2 à 200, reçu {bins!r}.",
        },
        "viz.option.rvf_few": {
            "en": "only {n} rows have both the fitted values {x!r} and the residuals {y!r}; at "
            "least {minimum} are needed.",
            "fr": "seulement {n} lignes ont à la fois les valeurs ajustées « {x} » et les "
            "résidus « {y} » ; il en faut au moins {minimum}.",
        },
    },
)


@dataclass(frozen=True)
class ResidualVsFittedData(Result):
    """What ``residual_vs_fitted`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the fitted values and of the residuals (canonical).
    x, y
        The fitted value and the residual of every row used.
    bin_x, bin_mean, bin_se, bin_sd, bin_n
        For each group of fitted values: their mean, the mean of the residuals, its standard
        error, the standard deviation of the residuals and the number of rows.
    n_obs, n_units
        Rows and units used.
    mean, sd
        Mean and standard deviation of all the residuals used.
    n_off
        Groups whose mean differs from 0 by more than 1.96 standard errors.
    correlation
        Correlation of the fitted values and the residuals (0 for a least-squares fit with a
        constant, by construction; not for a fit by instruments or a panel estimator).
    """

    x_name: str
    y_name: str
    x: FloatArray
    y: FloatArray
    bin_x: FloatArray
    bin_mean: FloatArray
    bin_se: FloatArray
    bin_sd: FloatArray
    bin_n: IntArray
    n_obs: int
    n_units: int
    mean: float
    sd: float
    n_off: int
    correlation: float

    def to_frame(self) -> pd.DataFrame:
        """Return the groups of fitted values.

        Returns
        -------
        pandas.DataFrame
            One row per group (index ``bin``): ``fitted``, ``mean``, ``se``, ``sd`` and ``n``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "fitted": self.bin_x,
                "mean": self.bin_mean,
                "se": self.bin_se,
                "sd": self.bin_sd,
                "n": self.bin_n,
            },
            index=pd.RangeIndex(self.bin_n.size, name="bin"),
        )


def residual_vs_fitted(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    bins: int = BINS,
    time: Any = None,
    lang: Lang | None = None,
) -> ResidualVsFittedData:
    """Cut the fitted values in groups and summarise the residuals in each.

    Parameters
    ----------
    panel
        The declared panel.
    x
        The column of fitted values.
    y
        The column of residuals.
    bins
        Number of groups, from 2 to 200 (default 20; fewer when there are fewer than 5 rows per
        group).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ResidualVsFittedData
        The rows used and the summary of each group.

    Raises
    ------
    VizError
        If ``bins`` is not a whole number from 2 to 200, or too few rows have both columns.
    DataError
        If a column is not in the panel or is not numeric.
    """
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or not 2 <= bins <= 200:
        key = "viz.option.rvf_bins"
        raise VizError(message(key, lang, bins=bins), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    fitted, resid = found.values("x")[:, 0], found.values("y")[:, 0]
    both = window.mask & np.isfinite(fitted) & np.isfinite(resid)
    names = (found.names("x")[0], found.names("y")[0])
    if int(both.sum()) < 2 * MIN_PER_BIN:
        key = "viz.option.rvf_few"
        raise VizError(
            message(key, lang, n=int(both.sum()), x=names[0], y=names[1], minimum=2 * MIN_PER_BIN),
            key=key,
        )
    xs, ys = fitted[both], resid[both]
    groups = min(int(bins), xs.size // MIN_PER_BIN)
    order = np.argsort(xs, kind="stable")
    code = np.empty(xs.size, dtype=np.int64)
    code[order] = np.arange(xs.size) * groups // xs.size  # equal-frequency groups
    n = np.bincount(code, minlength=groups)
    bx = np.bincount(code, weights=xs, minlength=groups) / n
    by = np.bincount(code, weights=ys, minlength=groups) / n
    spread = np.bincount(code, weights=(ys - by[code]) ** 2, minlength=groups)
    with np.errstate(invalid="ignore", divide="ignore"):
        sd = np.where(n > 1, np.sqrt(spread / np.maximum(n - 1, 1)), np.nan)
        se = sd / np.sqrt(n)
    off = np.isfinite(se) & (se > 0) & (np.abs(by) > 1.96 * se)
    sx, sy = float(np.std(xs)), float(np.std(ys))
    correlation = (
        float(np.mean((xs - xs.mean()) * (ys - ys.mean())) / (sx * sy)) if sx and sy else np.nan
    )
    return ResidualVsFittedData(
        x_name=names[0],
        y_name=names[1],
        x=xs,
        y=ys,
        bin_x=bx,
        bin_mean=by,
        bin_se=se,
        bin_sd=sd,
        bin_n=n.astype(np.int64),
        n_obs=int(xs.size),
        n_units=int(np.unique(arrays.unit_of_row[both]).size),
        mean=float(ys.mean()),
        sd=sy,
        n_off=int(off.sum()),
        correlation=correlation,
    )
