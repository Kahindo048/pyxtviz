"""``pyxtviz.data.scatter``: the between and within scatter plots of two variables.

Over the rows where both variables are observed, the *between* panel has one point per unit (the
means of ``x`` and of ``y``) and the *within* panel one point per observation (the deviations from
those means).  Each carries its least-squares line.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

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

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["PARTS", "ScatterData", "ScatterPart", "check_part", "scatter", "split_pair"]

#: The values of the argument ``part``.
PARTS: Final = ("between", "within", "both")

register_messages(
    "viz",
    {
        "viz.option.scatter_part": {
            "en": "part must be 'between', 'within' or 'both', got {part!r}.",
            "fr": "part doit valoir 'between', 'within' ou 'both', reçu {part!r}.",
        },
    },
)


@dataclass(frozen=True)
class ScatterPart:
    """Points and least-squares line of one panel of the figure.

    Attributes
    ----------
    x, y
        The points.
    slope, intercept
        Least-squares line of ``y`` on ``x`` (``NaN`` when ``x`` does not vary or there are fewer
        than two points).
    """

    x: FloatArray
    y: FloatArray
    slope: float
    intercept: float


@dataclass(frozen=True)
class ScatterData(Result):
    """What ``scatter`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the two variables (canonical, ``"L.x"`` for a term).
    between
        One point per unit: the unit means.
    within
        One point per observation: the deviations from the unit means.
    """

    x_name: str
    y_name: str
    between: ScatterPart
    within: ScatterPart

    def to_frame(self) -> pd.DataFrame:
        """Return the points of both panels in long form.

        Returns
        -------
        pandas.DataFrame
            Columns ``part``, ``x`` and ``y``.
        """
        import pandas as pd

        parts = {"between": self.between, "within": self.within}
        return pd.DataFrame(
            {
                "part": [name for name, p in parts.items() for _ in range(p.x.size)],
                "x": np.concatenate([p.x for p in parts.values()]),
                "y": np.concatenate([p.y for p in parts.values()]),
            }
        )


def split_pair(
    x: FloatArray,
    y: FloatArray,
    unit_of_row: IntArray,
    n_units: int,
    part: Literal["between", "within"],
) -> ScatterPart:
    """Return the points and the line of one panel over the rows where both variables are seen.

    Parameters
    ----------
    x, y
        The two variables on every row (``NaN`` where missing).
    unit_of_row
        Unit code of each row.
    n_units
        Number of units.
    part
        ``"between"`` (unit means) or ``"within"`` (deviations from them).

    Returns
    -------
    ScatterPart
        The points and the least-squares line.
    """
    both = ~np.isnan(x) & ~np.isnan(y)
    unit, xs, ys = unit_of_row[both], x[both], y[both]
    size = np.bincount(unit, minlength=n_units)
    safe = np.maximum(size, 1)
    mean_x = np.bincount(unit, weights=xs, minlength=n_units) / safe
    mean_y = np.bincount(unit, weights=ys, minlength=n_units) / safe
    if part == "between":
        px, py = mean_x[size > 0], mean_y[size > 0]
    else:
        px, py = xs - mean_x[unit], ys - mean_y[unit]
    if px.size > 1 and np.ptp(px) > 0:
        slope, intercept = (float(v) for v in np.polyfit(px, py, 1))
    else:
        slope, intercept = float("nan"), float("nan")
    return ScatterPart(px, py, slope, intercept)


def scatter(panel: ExtendedPanelLike, x: str, y: str, *, lang: Lang | None = None) -> ScatterData:
    """Compute the between and within scatter plots of ``y`` on ``x``.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables (columns or Stata-style terms).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ScatterData
        The points and lines of both panels.

    Raises
    ------
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
    arrays = found.arrays
    xs, ys = found.values("x")[:, 0], found.values("y")[:, 0]
    return ScatterData(
        x_name=found.names("x")[0],
        y_name=found.names("y")[0],
        between=split_pair(xs, ys, arrays.unit_of_row, arrays.n_units, "between"),
        within=split_pair(xs, ys, arrays.unit_of_row, arrays.n_units, "within"),
    )


def check_part(part: Any, lang: Lang | None) -> tuple[Literal["between", "within"], ...]:
    """Check the argument ``part`` and return the panels it asks for.

    Parameters
    ----------
    part
        Should be ``"between"``, ``"within"`` or ``"both"``.
    lang
        Language of the error.

    Returns
    -------
    tuple of str
        ``("between", "within")`` for ``"both"``, else the one panel.

    Raises
    ------
    VizError
        If ``part`` is none of the three.
    """
    if part not in PARTS:
        raise VizError(
            message("viz.option.scatter_part", lang, part=part), key="viz.option.scatter_part"
        )
    return ("between", "within") if part == "both" else (part,)
