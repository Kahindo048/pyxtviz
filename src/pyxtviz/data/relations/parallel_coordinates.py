"""``pyxtviz.data.parallel_coordinates``: the profile of each unit over several variables.

Each unit is summarised by the mean of each variable over its observed values in the window (units
with no value of a variable have none for it).  Every variable is then standardised across *all*
the units (``(mean - average of the means) / standard deviation of the means``, ``ddof=1``), so
that the variables, in different units of measure, can share one axis; a unit at 0 is average on
that variable, a unit at 2 is two standard deviations above.  A sample of ``DEFAULT_SAMPLE`` units
is drawn unless the call names them.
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

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "ParallelCoordinatesData", "parallel_coordinates"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 40

register_messages(
    "viz",
    {
        "viz.option.pc_two": {
            "en": "give at least two variables to compare (variables=[...]), got {n}.",
            "fr": "donnez au moins deux variables à comparer (variables=[...]), reçu {n}.",
        },
        "viz.option.pc_constant": {
            "en": "the variable {name!r} has the same mean in every unit: there is nothing to "
            "standardise.",
            "fr": "la variable {name!r} a la même moyenne dans toutes les unités : il n'y a rien "
            "à standardiser.",
        },
    },
)


@dataclass(frozen=True)
class ParallelCoordinatesData(Result):
    """What ``parallel_coordinates`` draws.

    Attributes
    ----------
    names
        The variables, in the order of the axes.
    selection
        The units drawn and how they were chosen.
    labels
        Identifier of each unit drawn, in the order of its code.
    z
        ``(n_drawn, n_variables)`` standardised mean of each unit drawn (``NaN`` where the unit has
        no value of the variable).
    mean
        ``(n_drawn, n_variables)`` the means before standardising.
    centre, spread
        Average and standard deviation (``ddof=1``) of the means of every unit, by variable.
    n_units
        Units with a mean of each variable (the ones the standardisation uses), by variable.
    automatic
        Whether the call named no variables and these were chosen.
    """

    names: tuple[str, ...]
    selection: UnitSelection
    labels: np.ndarray
    z: FloatArray
    mean: FloatArray
    centre: FloatArray
    spread: FloatArray
    n_units: np.ndarray
    automatic: bool = False

    def to_frame(self) -> pd.DataFrame:
        """Return the standardised means of the units drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit drawn (index ``unit``), one column per variable.
        """
        import pandas as pd

        return pd.DataFrame(
            self.z, index=pd.Index(self.labels, name="unit"), columns=list(self.names)
        )


def parallel_coordinates(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> ParallelCoordinatesData:
    """Summarise each unit by the mean of each variable and standardise the means.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two numeric variables; when omitted, the first numeric variables that change over
        time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.  The standardisation uses every unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ParallelCoordinatesData
        The profile of each unit drawn.

    Raises
    ------
    VizError
        If fewer than two variables are given or can be chosen, or a variable has the same mean in
        every unit.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variables=variables, auto="variables", lang=lang)
    names = found.names("variables")
    if len(names) < 2:
        key = "viz.option.pc_two"
        raise VizError(message(key, lang, n=len(names)), key=key)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    values = np.where(window.mask[:, None], found.values("variables"), np.nan)
    k = len(names)
    means = np.full((arrays.n_units, k), np.nan)
    unit = arrays.unit_of_row
    for j in range(k):
        seen = ~np.isnan(values[:, j])
        count = np.bincount(unit[seen], minlength=arrays.n_units)
        total = np.bincount(unit[seen], weights=values[seen, j], minlength=arrays.n_units)
        means[count > 0, j] = total[count > 0] / count[count > 0]
    centre = np.nanmean(means, axis=0)
    with np.errstate(invalid="ignore"):
        spread = np.nanstd(means, axis=0, ddof=1)
    for j in range(k):
        if not spread[j] > 0:
            key = "viz.option.pc_constant"
            raise VizError(message(key, lang, name=names[j]), key=key)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=means[:, 0],
        lang=lang,
    )
    drawn = selection.codes
    return ParallelCoordinatesData(
        names=names,
        selection=selection,
        labels=arrays.unit_labels[drawn],
        z=(means[drawn] - centre) / spread,
        mean=means[drawn],
        centre=centre,
        spread=spread,
        n_units=(~np.isnan(means)).sum(axis=0).astype(np.int64),
        automatic=variables is None,
    )
