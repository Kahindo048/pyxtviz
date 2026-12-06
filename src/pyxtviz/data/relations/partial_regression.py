"""``pyxtviz.data.partial_regression``: the relation of ``y`` and ``x`` holding other variables.

The added-variable plot (Frisch-Waugh-Lovell).  Over the rows where ``y``, ``x`` and every control
are observed, each of ``y`` and ``x`` is regressed on the controls (and, with ``unit_effects``, on
a constant for each unit, which is done by taking deviations from the unit means); what is left,
the residuals ``e_y`` and ``e_x``, is what the controls do not explain.  The slope of ``e_y`` on
``e_x`` is exactly the coefficient of ``x`` in the regression of ``y`` on ``x`` and the controls
(with the unit effects).  Its standard error is the ordinary one of least squares with the degrees
of freedom of that full regression (rows, minus the coefficients, minus one constant per unit): it
treats the rows as independent, so it is a guide to the size of the effect, not a panel-robust one.
More than ``MAX_POINTS`` rows are drawn at a reproducible sample; the numbers use every row.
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
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_POINTS", "PartialRegressionData", "partial_regression"]

#: Points drawn at most (a reproducible sample of the rows beyond).
MAX_POINTS: Final = 20_000

register_messages(
    "viz",
    {
        "viz.option.pr_few": {
            "en": "only {n} complete rows for {names}: at least {minimum} are needed.",
            "fr": "seules {n} lignes complètes pour {names} : il en faut au moins {minimum}.",
        },
        "viz.option.pr_controls": {
            "en": "controls must be variable names (a list of columns), not {got!r}; {name!r} is "
            "also the variable x or y.",
            "fr": "controls doit être une liste de variables, pas {got!r} ; {name!r} est aussi la "
            "variable x ou y.",
        },
        "viz.option.pr_singular": {
            "en": "the controls explain {x!r} entirely or are collinear: there is nothing left of "
            "{x!r} to relate to {y!r}.",
            "fr": "les contrôles expliquent {x!r} en entier ou sont colinéaires : il ne reste rien "
            "de {x!r} à relier à {y!r}.",
        },
    },
)


@dataclass(frozen=True)
class PartialRegressionData(Result):
    """What ``partial_regression`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    controls
        Names of the controls (possibly none).
    unit_effects
        Whether a constant per unit was taken out.
    ex, ey
        The residuals of ``x`` and of ``y`` (the points drawn; a sample when there are many rows).
    slope, std_error
        Coefficient of ``x`` in the full regression and its ordinary standard error.
    partial_r
        Correlation of ``e_x`` and ``e_y`` (the partial correlation).
    raw_slope
        Slope of ``y`` on ``x`` with nothing held, over the same rows, for comparison.
    n, n_units, df
        Rows, units and degrees of freedom of the full regression.
    """

    x_name: str
    y_name: str
    controls: tuple[str, ...]
    unit_effects: bool
    ex: FloatArray
    ey: FloatArray
    slope: float
    std_error: float
    partial_r: float
    raw_slope: float
    n: int
    n_units: int
    df: int

    def to_frame(self) -> pd.DataFrame:
        """Return the points drawn as a table.

        Returns
        -------
        pandas.DataFrame
            One row per point: ``ex`` and ``ey``.
        """
        import pandas as pd

        return pd.DataFrame({"ex": self.ex, "ey": self.ey})


def _demean(values: FloatArray, unit: np.ndarray, n_units: int) -> FloatArray:
    """Subtract the mean of its unit from each row (a column or a matrix)."""
    count = np.bincount(unit, minlength=n_units).astype(float)
    out = np.array(values, dtype=float)
    if out.ndim == 1:
        out -= (np.bincount(unit, weights=out, minlength=n_units) / np.maximum(count, 1))[unit]
        return out
    for j in range(out.shape[1]):
        out[:, j] -= (
            np.bincount(unit, weights=out[:, j], minlength=n_units) / np.maximum(count, 1)
        )[unit]
    return out


def partial_regression(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    controls: Sequence[str] = (),
    unit_effects: bool = True,
    sample_seed: int = 0,
    time: Any = None,
    lang: Lang | None = None,
) -> PartialRegressionData:
    """Compute the added-variable plot of ``y`` on ``x`` given some controls.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variable of interest and of the outcome (columns or Stata-style terms).
    controls
        Names of the variables to hold constant (possibly none).
    unit_effects
        Also take out a constant per unit (default ``True``).
    sample_seed
        Seed of the sample of rows drawn when there are more than 20 000.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    PartialRegressionData
        The residuals, the coefficient and its standard error.

    Raises
    ------
    VizError
        If fewer than 10 complete rows remain, ``controls`` is not a list of names, or the controls
        explain ``x`` entirely.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if isinstance(controls, str):
        controls = (controls,)
    if not isinstance(controls, (list, tuple)) or not all(isinstance(c, str) for c in controls):
        key = "viz.option.pr_controls"
        raise VizError(message(key, lang, got=controls, name=""), key=key)
    found = resolve_variables(
        panel,
        x=x,
        y=y,
        variables=list(controls) or None,
        required=("x", "y"),
        lang=lang,
    )
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    names = (found.names("x")[0], found.names("y")[0])
    held = tuple(found.names("variables")) if controls else ()
    block = np.column_stack(
        [found.values("x")[:, 0], found.values("y")[:, 0]]
        + ([found.values("variables")] if controls else [])
    )
    complete = window.mask & ~np.isnan(block).any(axis=1)
    if int(complete.sum()) < 10:
        key = "viz.option.pr_few"
        raise VizError(
            message(key, lang, n=int(complete.sum()), names=", ".join([*names, *held]), minimum=10),
            key=key,
        )
    rows = block[complete]
    unit = arrays.unit_of_row[complete]
    n_units = int(np.unique(unit).size)
    rows = _demean(rows, unit, arrays.n_units) if unit_effects else rows - rows.mean(axis=0)
    xs, ys = rows[:, 0], rows[:, 1]
    z = rows[:, 2:]
    if z.shape[1]:
        coef, _, rank, _ = np.linalg.lstsq(z, np.column_stack([xs, ys]), rcond=None)
        ex, ey = xs - z @ coef[:, 0], ys - z @ coef[:, 1]
        used = int(rank)
    else:
        ex, ey, used = xs, ys, 0
    sxx = float(np.sum(ex * ex))
    if not sxx > 1e-12 * max(float(np.sum(xs * xs)), 1e-300):
        key = "viz.option.pr_singular"
        raise VizError(message(key, lang, x=names[0], y=names[1]), key=key)
    slope = float(np.sum(ex * ey) / sxx)
    resid = ey - slope * ex
    n = int(ex.size)
    df = n - used - 1 - (n_units if unit_effects else 1)
    se = float(np.sqrt(np.sum(resid * resid) / df / sxx)) if df > 0 else float("nan")
    syy = float(np.sum(ey * ey))
    partial_r = float(np.sum(ex * ey) / np.sqrt(sxx * syy)) if syy > 0 else float("nan")
    raw = float(np.sum(xs * ys) / np.sum(xs * xs)) if np.sum(xs * xs) > 0 else float("nan")
    if n > MAX_POINTS:
        keep = np.sort(np.random.default_rng(sample_seed).choice(n, size=MAX_POINTS, replace=False))
        ex_drawn, ey_drawn = ex[keep], ey[keep]
    else:
        ex_drawn, ey_drawn = ex, ey
    return PartialRegressionData(
        x_name=names[0],
        y_name=names[1],
        controls=held,
        unit_effects=bool(unit_effects),
        ex=ex_drawn,
        ey=ey_drawn,
        slope=slope,
        std_error=se,
        partial_r=partial_r,
        raw_slope=raw,
        n=n,
        n_units=n_units,
        df=int(df),
    )
