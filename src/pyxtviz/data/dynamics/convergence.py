"""``pyxtviz.data.convergence``: do the units that start low grow faster (beta convergence).

For each unit with a positive value in two periods at least ``MIN_SPAN`` calendar periods apart, the
first and the last observed value of the window give an *initial level* (the logarithm of the first
value) and an *average growth* (the difference of the logarithms divided by the calendar periods
between the two observations).  The least-squares line of growth on the initial level has a slope
``beta``: a negative ``beta`` means that units that start low grow faster, that is,
convergence.  The standard error is the ordinary one of least squares; the "speed" of convergence
of the literature is not computed here.  This describes the units; it is not a growth regression
with controls.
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

__all__ = ["MIN_SPAN", "MIN_UNITS", "ConvergenceData", "convergence"]

#: Calendar periods a unit must be observed over (first to last value) to count.
MIN_SPAN: Final = 2

#: Units needed to draw the relation.
MIN_UNITS: Final = 5

register_messages(
    "viz",
    {
        "viz.option.conv_positive": {
            "en": "the variable {name!r} has {n} value(s) that are not positive: a growth rate in "
            "logarithms needs positive values.",
            "fr": "la variable {name!r} a {n} valeur(s) qui ne sont pas positives : un taux de "
            "croissance en logarithmes demande des valeurs positives.",
        },
        "viz.option.conv_few": {
            "en": "only {n} unit(s) of {name!r} are observed over {span} periods or more with a "
            "positive value: at least {minimum} are needed.",
            "fr": "seules {n} unité(s) de {name!r} sont observées sur {span} périodes ou plus avec "
            "une valeur positive : il en faut au moins {minimum}.",
        },
    },
)


@dataclass(frozen=True)
class ConvergenceData(Result):
    """What ``convergence`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    labels
        Identifier of each unit drawn.
    initial
        Logarithm of the first value of each unit in the window.
    growth
        Average growth per calendar period of each unit (log difference over the span).
    span
        Calendar periods between the first and the last value of each unit.
    beta, intercept, std_error
        Least-squares line of ``growth`` on ``initial``, and the standard error of ``beta``.
    r_squared
        Share of the variance of the growth that the initial level explains.
    n_units, n_total
        Units drawn, and units of the panel.
    """

    variable: str
    automatic: bool
    labels: np.ndarray
    initial: FloatArray
    growth: FloatArray
    span: IntArray
    beta: float
    intercept: float
    std_error: float
    r_squared: float
    n_units: int
    n_total: int

    @property
    def converges(self) -> bool:
        """Whether the slope is negative: the units that start low grow faster."""
        return bool(self.beta < 0)

    def to_frame(self) -> pd.DataFrame:
        """Return the point of each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``initial`` (log), ``growth`` and ``span``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"initial": self.initial, "growth": self.growth, "span": self.span},
            index=pd.Index(self.labels, name="unit"),
        )


def convergence(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> ConvergenceData:
    """Relate the average growth of each unit to its initial level.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (positive values); when omitted, the first numeric variable
        that changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ConvergenceData
        The point of each unit and the line through them.

    Raises
    ------
    VizError
        If the variable has values that are not positive, or fewer than 5 units can be drawn.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    seen = window.mask & np.isfinite(y)
    not_positive = int((y[seen] <= 0).sum())
    if not_positive:
        key = "viz.option.conv_positive"
        raise VizError(message(key, lang, name=name, n=not_positive), key=key)
    unit, period, value = arrays.unit_of_row[seen], arrays.time_index[seen], np.log(y[seen])
    # rows are sorted by unit then period: the first and the last row of each unit
    first = np.flatnonzero(np.r_[True, unit[1:] != unit[:-1]])
    last = np.r_[first[1:] - 1, unit.size - 1]
    span = period[last] - period[first]
    keep = span >= MIN_SPAN
    if int(keep.sum()) < MIN_UNITS:
        key = "viz.option.conv_few"
        raise VizError(
            message(key, lang, n=int(keep.sum()), name=name, span=MIN_SPAN, minimum=MIN_UNITS),
            key=key,
        )
    initial = value[first][keep]
    growth = (value[last][keep] - value[first][keep]) / span[keep]
    beta, intercept, se, _ = ols_line(initial, growth)
    sd_x, sd_y = float(np.std(initial)), float(np.std(growth))
    r = (
        float(np.mean((initial - initial.mean()) * (growth - growth.mean())) / (sd_x * sd_y))
        if sd_x > 0 and sd_y > 0
        else float("nan")
    )
    return ConvergenceData(
        variable=name,
        automatic=found.automatic,
        labels=arrays.unit_labels[unit[first]][keep],
        initial=initial,
        growth=growth,
        span=span[keep].astype(np.int64),
        beta=beta,
        intercept=intercept,
        std_error=se,
        r_squared=r * r,
        n_units=int(keep.sum()),
        n_total=arrays.n_units,
    )
