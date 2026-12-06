"""``pyxtviz.data.simpson_check``: do the pooled slope and the within slope have the same sign.

Three least-squares slopes of ``y`` on ``x``, over the rows where both are observed:

* ``pooled``: all the rows together, as if the panel were one big cross-section;
* ``between``: the means of the units (one point per unit);
* ``within``: the deviations from the unit means (what a unit fixed effect leaves).

When the pooled slope and the within slope have opposite signs, the relation across units is the
reverse of the relation inside units: Simpson's paradox.  The standard error of each slope is the
ordinary one of least squares (``pooled`` and ``within`` treat the rows as independent, which the
rows of a panel are not: read the intervals as a guide to the size of the gap between the slopes,
not as a test).  The ``within`` degrees of freedom are ``n - units - 1``.  A sample of units, with
their own points and lines, goes with them so that the figure can show what the slopes mean.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, resolve_time, resolve_variables, select_units
from pyxtviz.data._results import Result
from pyxtviz.data._slopes import ols_line

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "VERDICTS", "SimpsonCheckData", "SlopeEstimate", "simpson_check"]

#: Units whose points and lines are drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 12

#: The possible verdicts, in the words of ``SimpsonCheckData.verdict``.
VERDICTS: Final = ("same_sign", "reversal", "no_slope")

register_messages(
    "viz",
    {
        "viz.option.simpson_few": {
            "en": "{n} rows of {x!r} and {y!r} are observed in units seen twice or more: at least "
            "{minimum} are needed to compare the slopes.",
            "fr": "{n} lignes de {x!r} et {y!r} sont observées dans des unités vues au moins deux "
            "fois : il en faut au moins {minimum} pour comparer les pentes.",
        },
    },
)


@dataclass(frozen=True)
class SlopeEstimate:
    """A slope with its standard error and the number of points behind it.

    Attributes
    ----------
    slope, std_error
        The slope and its ordinary least-squares standard error (``NaN`` when it has none).
    n
        Points (rows, or units for the between slope).
    intercept
        Intercept of the line (``NaN`` when it has none).
    """

    slope: float
    std_error: float
    n: int
    intercept: float = float("nan")

    def interval(self, z: float = 1.96) -> tuple[float, float]:
        """Return ``slope ± z * std_error``."""
        return self.slope - z * self.std_error, self.slope + z * self.std_error


@dataclass(frozen=True)
class SimpsonCheckData(Result):
    """What ``simpson_check`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    pooled, between, within
        The three slopes.
    verdict
        ``"reversal"`` when the pooled and the within slopes have opposite signs, ``"same_sign"``
        when they have the same sign, ``"no_slope"`` when one of them does not exist.
    selection
        The units whose points are drawn and how they were chosen.
    points_x, points_y
        The points of each of those units.
    unit_slope, unit_intercept
        The line of each of those units (``NaN`` where it has none).
    n_obs, n_units
        Rows and units behind the slopes.
    """

    x_name: str
    y_name: str
    pooled: SlopeEstimate
    between: SlopeEstimate
    within: SlopeEstimate
    verdict: str
    selection: UnitSelection
    points_x: tuple[FloatArray, ...]
    points_y: tuple[FloatArray, ...]
    unit_slope: FloatArray
    unit_intercept: FloatArray
    n_obs: int
    n_units: int

    def to_frame(self) -> pd.DataFrame:
        """Return the three slopes.

        Returns
        -------
        pandas.DataFrame
            One row per slope (``pooled``, ``between``, ``within``): ``slope``, ``std_error``,
            ``low``, ``high`` and ``n``.
        """
        import pandas as pd

        rows = {"pooled": self.pooled, "between": self.between, "within": self.within}
        return pd.DataFrame(
            {
                "slope": [e.slope for e in rows.values()],
                "std_error": [e.std_error for e in rows.values()],
                "low": [e.interval()[0] for e in rows.values()],
                "high": [e.interval()[1] for e in rows.values()],
                "n": [e.n for e in rows.values()],
            },
            index=pd.Index(list(rows), name="part"),
        )


def simpson_check(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> SimpsonCheckData:
    """Compare the pooled, between and within slopes of ``y`` on ``x``.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    units, sample, seed, highlight
        The units whose points are drawn (see :func:`pyxtviz.data._common.select_units`); by
        default a reproducible sample of :data:`DEFAULT_SAMPLE`.  The slopes use every unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SimpsonCheckData
        The three slopes, the verdict and the points of the units drawn.

    Raises
    ------
    VizError
        If fewer than 10 rows belong to a unit seen twice or more.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    both = window.mask & ~np.isnan(xs) & ~np.isnan(ys)
    unit = arrays.unit_of_row[both]
    count = np.bincount(unit, minlength=arrays.n_units)
    keep = count[unit] >= 2
    names = (found.names("x")[0], found.names("y")[0])
    if int(keep.sum()) < 10:
        key = "viz.option.simpson_few"
        raise VizError(
            message(key, lang, n=int(keep.sum()), x=names[0], y=names[1], minimum=10), key=key
        )
    px, py, pu = xs[both][keep], ys[both][keep], unit[keep]
    size = np.bincount(pu, minlength=arrays.n_units)
    present = size > 0
    mean_x = np.bincount(pu, weights=px, minlength=arrays.n_units)[present] / size[present]
    mean_y = np.bincount(pu, weights=py, minlength=arrays.n_units)[present] / size[present]
    pooled = _estimate(px, py, 2)
    between = _estimate(mean_x, mean_y, 2)
    dx = px - (np.bincount(pu, weights=px, minlength=arrays.n_units) / np.maximum(size, 1))[pu]
    dy = py - (np.bincount(pu, weights=py, minlength=arrays.n_units) / np.maximum(size, 1))[pu]
    within = _estimate(dx, dy, 1 + int(present.sum()))
    if np.isfinite(pooled.slope) and np.isfinite(within.slope) and pooled.slope * within.slope != 0:
        verdict = "reversal" if pooled.slope * within.slope < 0 else "same_sign"
    else:
        verdict = "no_slope"
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(both, ys, np.nan),
        lang=lang,
    )
    xs_u, ys_u, slopes, intercepts = [], [], [], []
    for code in selection.codes.tolist():
        rows = slice(int(arrays.offsets[code]), int(arrays.offsets[code + 1]))
        ok = both[rows]
        ux, uy = xs[rows][ok], ys[rows][ok]
        slope, intercept, _, _ = ols_line(ux, uy)
        xs_u.append(ux)
        ys_u.append(uy)
        slopes.append(slope)
        intercepts.append(intercept)
    return SimpsonCheckData(
        x_name=names[0],
        y_name=names[1],
        pooled=pooled,
        between=between,
        within=within,
        verdict=verdict,
        selection=selection,
        points_x=tuple(xs_u),
        points_y=tuple(ys_u),
        unit_slope=np.array(slopes),
        unit_intercept=np.array(intercepts),
        n_obs=int(px.size),
        n_units=int(present.sum()),
    )


def _estimate(x: FloatArray, y: FloatArray, parameters: int) -> SlopeEstimate:
    """Fit a line through the points; ``parameters`` is what the fit used up (for the d.f.)."""
    n = x.size
    dx = x - x.mean()
    sxx = float(np.sum(dx * dx))
    if n <= parameters or not sxx > 0:
        return SlopeEstimate(float("nan"), float("nan"), int(n))
    slope = float(np.sum(dx * (y - y.mean())) / sxx)
    resid = (y - y.mean()) - slope * dx
    s2 = float(np.sum(resid * resid) / (n - parameters))
    return SlopeEstimate(
        slope, float(np.sqrt(s2 / sxx)), int(n), float(y.mean() - slope * x.mean())
    )
