"""``pyxtviz.data.caterpillar_units``: the mean of each unit with an interval, in order.

For each unit drawn, the mean of its own values, its standard error and a Student ``t`` interval for
that mean (``n - 1`` degrees of freedom, level 0.95 by default); the units are put in order of
their mean, the highest first.  A unit with one value has a mean but no interval, and one with no
value is left out.  The interval is a description of how well each unit's mean is known from its
own periods (it supposes the periods of a unit to be independent, which a persistent variable is
not); it is not a test that two units differ.  ``overall_mean`` is the mean of all the units' means
drawn from the whole panel, to see which units are above and below.
"""

from __future__ import annotations

from collections.abc import Sequence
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
from pyxtviz.data._common import (
    UnitSelection,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "LEVEL", "CaterpillarUnitsData", "caterpillar_units"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 100

#: Coverage of the interval of each mean.
LEVEL: Final = 0.95

register_messages(
    "viz",
    {
        "viz.option.cat_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement compris entre 0 et 1, reçu {level!r}.",
        },
    },
)


@dataclass(frozen=True)
class CaterpillarUnitsData(Result):
    """What ``caterpillar_units`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    level
        Coverage of the intervals.
    selection
        The units drawn (see :class:`pyxtviz.data._common.UnitSelection`).
    order
        Codes of the units in the order drawn (highest mean first), the units with a value only.
    labels
        Identifier of the unit of each row.
    n_obs
        Values of each unit.
    mean, se, low, high
        Mean, standard error of the mean and bounds of the interval of each unit (``NaN`` for a
        unit with one value).
    overall_mean
        Mean of the unit means over the units with a value in the whole panel.
    """

    variable: str
    automatic: bool
    level: float
    selection: UnitSelection
    order: IntArray
    labels: np.ndarray
    n_obs: IntArray
    mean: FloatArray
    se: FloatArray
    low: FloatArray
    high: FloatArray
    overall_mean: float

    def to_frame(self) -> pd.DataFrame:
        """Return the numbers of each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``), in the order drawn: ``n_obs``, ``mean``, ``se``,
            ``low`` and ``high``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "n_obs": self.n_obs,
                "mean": self.mean,
                "se": self.se,
                "low": self.low,
                "high": self.high,
            },
            index=pd.Index(self.labels, name="unit"),
        )


def caterpillar_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    level: float = LEVEL,
    lang: Lang | None = None,
) -> CaterpillarUnitsData:
    """Compute the mean of each unit drawn with a ``t`` interval, in order of the mean.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    level
        Coverage of the intervals, strictly between 0 and 1 (default 0.95).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CaterpillarUnitsData
        The means and intervals.

    Raises
    ------
    VizError
        If an option is invalid (the message names it) or no drawn unit has a value.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(level, bool) or not isinstance(level, (int, float, np.floating)):
        level = float("nan")
    if not 0.0 < level < 1.0:
        raise VizError(
            message("viz.option.cat_level", lang, level=level), key="viz.option.cat_level"
        )
    from scipy.stats import t as student

    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    y = np.where(window.mask, arrays.values[:, 0], np.nan)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=y,
        lang=lang,
    )
    seen = ~np.isnan(y)
    size = np.bincount(arrays.unit_of_row[seen], minlength=arrays.n_units)
    total = np.bincount(arrays.unit_of_row[seen], weights=y[seen], minlength=arrays.n_units)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(size > 0, total / np.maximum(size, 1), np.nan)
    deviation = np.where(seen, y - np.nan_to_num(mean)[arrays.unit_of_row], 0.0)
    spread = np.bincount(arrays.unit_of_row, weights=deviation**2, minlength=arrays.n_units)
    with np.errstate(invalid="ignore", divide="ignore"):
        se = np.where(
            size > 1, np.sqrt(spread / np.maximum(size - 1, 1) / np.maximum(size, 1)), np.nan
        )
    rows = selection.codes[size[selection.codes] > 0]
    if rows.size == 0:
        key = "viz.option.variable_empty"
        raise VizError(message(key, lang, name=found.names("variable")[0]), key=key)
    rows = rows[np.argsort(-mean[rows], kind="stable")]
    critical = np.where(
        size[rows] > 1, student.ppf(0.5 + level / 2, np.maximum(size[rows] - 1, 1)), np.nan
    )
    with np.errstate(invalid="ignore"):
        half = critical * se[rows]
    return CaterpillarUnitsData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        level=float(level),
        selection=selection,
        order=rows.astype(np.int64),
        labels=arrays.unit_labels[rows],
        n_obs=size[rows].astype(np.int64),
        mean=mean[rows],
        se=se[rows],
        low=mean[rows] - half,
        high=mean[rows] + half,
        overall_mean=float(np.mean(mean[size > 0])),
    )
