"""``pyxtviz.data.within_scatter_binned``: the relation of ``y`` and ``x`` net of the units, binned.

Over the rows where both variables are observed and whose unit has at least two such rows, both
variables are replaced by their deviation from the mean of their unit (what a unit fixed effect
removes).  The deviations of ``x`` are cut in ``bins`` groups of (nearly) the same number of rows;
each group is summarised by the mean of ``x`` and the mean of ``y`` (with the standard error of
that mean).  A cloud of a million points becomes ``bins`` points that show the shape of the
relation, and the least-squares line through all the deviations is given for reference.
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
from pyxtviz.data._slopes import ols_line

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["BINS", "MIN_PER_BIN", "WithinScatterBinnedData", "within_scatter_binned"]

#: Groups the deviations of ``x`` are cut in.
BINS: Final = 20

#: Rows a group needs on average (fewer rows give fewer groups).
MIN_PER_BIN: Final = 5

register_messages(
    "viz",
    {
        "viz.option.wsb_bins": {
            "en": "bins={bins!r}: give a whole number of groups from 2 to 200.",
            "fr": "bins={bins!r} : donnez un nombre entier de groupes de 2 à 200.",
        },
        "viz.option.wsb_few": {
            "en": "only {n} rows of {x!r} and {y!r} belong to a unit seen twice: at least "
            "{minimum} are needed.",
            "fr": "seules {n} lignes de {x!r} et {y!r} appartiennent à une unité vue deux fois : "
            "il en faut au moins {minimum}.",
        },
    },
)


@dataclass(frozen=True)
class WithinScatterBinnedData(Result):
    """What ``within_scatter_binned`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables (canonical).
    x, y
        Mean deviation of ``x`` and of ``y`` in each group.
    y_se
        Standard error of the mean of ``y`` in each group (``NaN`` for a group of one row).
    n
        Rows of each group.
    slope, intercept
        Least-squares line through all the deviations (not through the group means).
    correlation
        Correlation of the deviations.
    n_obs, n_units
        Rows and units behind the figure.
    """

    x_name: str
    y_name: str
    x: FloatArray
    y: FloatArray
    y_se: FloatArray
    n: IntArray
    slope: float
    intercept: float
    correlation: float
    n_obs: int
    n_units: int

    def to_frame(self) -> pd.DataFrame:
        """Return the groups as a table.

        Returns
        -------
        pandas.DataFrame
            One row per group: ``x``, ``y``, ``y_se`` and ``n``.
        """
        import pandas as pd

        return pd.DataFrame({"x": self.x, "y": self.y, "y_se": self.y_se, "n": self.n})


def within_scatter_binned(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    bins: int = BINS,
    time: Any = None,
    lang: Lang | None = None,
) -> WithinScatterBinnedData:
    """Cut the within deviations of ``x`` in groups and summarise ``y`` in each.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    bins
        Number of groups, from 2 to 200 (default 20; fewer when there are fewer than 5 rows per
        group).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    WithinScatterBinnedData
        The groups and the line.

    Raises
    ------
    VizError
        If ``bins`` is not a whole number from 2 to 200, or too few rows belong to a unit seen
        twice.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or not 2 <= bins <= 200:
        key = "viz.option.wsb_bins"
        raise VizError(message(key, lang, bins=bins), key=key)
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    both = window.mask & ~np.isnan(xs) & ~np.isnan(ys)
    unit = arrays.unit_of_row[both]
    count = np.bincount(unit, minlength=arrays.n_units)
    keep = count[unit] >= 2
    xs_k, ys_k, unit_k = xs[both][keep], ys[both][keep], unit[keep]
    names = (found.names("x")[0], found.names("y")[0])
    if xs_k.size < 2 * MIN_PER_BIN:
        key = "viz.option.wsb_few"
        raise VizError(
            message(key, lang, n=int(xs_k.size), x=names[0], y=names[1], minimum=2 * MIN_PER_BIN),
            key=key,
        )
    size = np.bincount(unit_k, minlength=arrays.n_units)
    mean_x = np.bincount(unit_k, weights=xs_k, minlength=arrays.n_units) / np.maximum(size, 1)
    mean_y = np.bincount(unit_k, weights=ys_k, minlength=arrays.n_units) / np.maximum(size, 1)
    dx, dy = xs_k - mean_x[unit_k], ys_k - mean_y[unit_k]
    groups = min(int(bins), dx.size // MIN_PER_BIN)
    order = np.argsort(dx, kind="stable")
    code = np.empty(dx.size, dtype=np.int64)
    code[order] = np.arange(dx.size) * groups // dx.size  # equal-frequency groups
    n = np.bincount(code, minlength=groups)
    bx = np.bincount(code, weights=dx, minlength=groups) / n
    by = np.bincount(code, weights=dy, minlength=groups) / n
    spread = np.bincount(code, weights=(dy - by[code]) ** 2, minlength=groups)
    with np.errstate(invalid="ignore", divide="ignore"):
        se = np.where(n > 1, np.sqrt(spread / np.maximum(n - 1, 1) / n), np.nan)
    slope, intercept, _, _ = ols_line(dx, dy)
    sx, sy = float(np.std(dx)), float(np.std(dy))
    correlation = float(np.mean(dx * dy) / (sx * sy)) if sx > 0 and sy > 0 else float("nan")
    return WithinScatterBinnedData(
        x_name=names[0],
        y_name=names[1],
        x=bx,
        y=by,
        y_se=se,
        n=n.astype(np.int64),
        slope=slope,
        intercept=intercept,
        correlation=correlation,
        n_obs=int(dx.size),
        n_units=int((size > 0).sum()),
    )
