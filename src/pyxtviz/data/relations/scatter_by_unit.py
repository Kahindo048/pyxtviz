"""``pyxtviz.data.scatter_by_unit``: the relation of ``y`` to ``x`` inside each unit.

For each unit drawn, its own points and its least-squares line of ``y`` on ``x`` (over the rows
where both are observed); for the whole panel, the pooled slope (all the observations in one
regression) and the within slope (the same regression after removing each unit's means, the slope
a fixed-effects estimator uses).  A line is only fitted to a unit with at least two points and some
variation in ``x``.  This is a description of the data, not an estimate to rely on: a unit's line
rests on a handful of points.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, Lang

from pyxtviz.data._common import UnitSelection, resolve_variables, select_units
from pyxtviz.data._results import Result
from pyxtviz.data.relations.scatter import split_pair

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "ScatterByUnitData", "UnitFit", "scatter_by_unit"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 12


@dataclass(frozen=True)
class UnitFit:
    """The points and the line of one unit.

    Attributes
    ----------
    label
        The unit's identifier.
    code
        Its code in the panel (``0 .. n_units - 1``).
    x, y
        Its points (rows where both variables are observed).
    slope, intercept
        Least-squares line of ``y`` on ``x`` (``NaN`` for fewer than two points or no variation
        in ``x``).
    """

    label: Any
    code: int
    x: FloatArray
    y: FloatArray
    slope: float
    intercept: float


@dataclass(frozen=True)
class ScatterByUnitData(Result):
    """What ``scatter_by_unit`` draws.

    Attributes
    ----------
    x_name, y_name
        The two variables (canonical names).
    selection
        The units drawn (see :class:`pyxtviz.data._common.UnitSelection`).
    units
        The points and line of each unit drawn, in the order of the panel.
    pooled_slope, pooled_intercept
        Least-squares line of all the observations of the panel.
    within_slope
        Slope after removing each unit's means, over all the observations of the panel.
    """

    x_name: str
    y_name: str
    selection: UnitSelection
    units: tuple[UnitFit, ...]
    pooled_slope: float
    pooled_intercept: float
    within_slope: float

    def to_frame(self) -> pd.DataFrame:
        """Return the line of each unit drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``n``, ``slope`` and ``intercept``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n": [u.x.size for u in self.units],
                "slope": [u.slope for u in self.units],
                "intercept": [u.intercept for u in self.units],
            },
            index=pd.Index([u.label for u in self.units], name="unit"),
        )


def _line(x: FloatArray, y: FloatArray) -> tuple[float, float]:
    """Return the slope and intercept of ``y`` on ``x``, ``NaN`` if there is no line to fit."""
    if x.size < 2 or float(np.ptp(x)) == 0.0:
        return float("nan"), float("nan")
    slope, intercept = np.polyfit(x, y, 1)
    return float(slope), float(intercept)


def scatter_by_unit(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    lang: Lang | None = None,
) -> ScatterByUnitData:
    """Compute the points and the line of ``y`` on ``x`` of each unit drawn.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the two variables (columns or Stata-style terms).
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ScatterByUnitData
        The units' lines and the pooled and within slopes.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    both = ~np.isnan(xs) & ~np.isnan(ys)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=ys,
        lang=lang,
    )
    fits: list[UnitFit] = []
    for code in selection.codes.tolist():
        rows = slice(int(arrays.offsets[code]), int(arrays.offsets[code + 1]))
        keep = both[rows]
        px, py = xs[rows][keep], ys[rows][keep]
        slope, intercept = _line(px, py)
        fits.append(UnitFit(arrays.unit_labels[code], int(code), px, py, slope, intercept))
    pooled_slope, pooled_intercept = _line(xs[both], ys[both])
    within = split_pair(xs, ys, arrays.unit_of_row, arrays.n_units, "within")
    return ScatterByUnitData(
        x_name=found.names("x")[0],
        y_name=found.names("y")[0],
        selection=selection,
        units=tuple(fits),
        pooled_slope=pooled_slope,
        pooled_intercept=pooled_intercept,
        within_slope=within.slope,
    )
