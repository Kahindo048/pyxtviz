"""``pyxtviz.data.unit_radar``: a few units compared on several variables at once (radar chart).

Each unit is summarised by the mean of each variable over its observed values in the window.  Every
variable is then scaled to 0-1 across *all* the units: 0 is the smallest mean of any unit, 1 the
largest (``(mean - min) / (max - min)``), so that variables in different units of measure share one
scale and the spokes of the radar are comparable.  A unit with no value of a variable has no point
on that spoke.  Between 3 and ``MAX_VARIABLES`` variables are needed (a radar of two is a line);
a few units are drawn, ``DEFAULT_SAMPLE`` by default (a reproducible sample), at most ``MAX_UNITS``.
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

__all__ = ["DEFAULT_SAMPLE", "MAX_UNITS", "MAX_VARIABLES", "UnitRadarData", "unit_radar"]

#: Units drawn when the call does not say.
DEFAULT_SAMPLE: Final = 4

#: Most units drawn.
MAX_UNITS: Final = 6

#: Most variables (spokes).
MAX_VARIABLES: Final = 12

register_messages(
    "viz",
    {
        "viz.option.radar_variables": {
            "en": "give between 3 and {limit} variables for a radar chart (variables=[...]), "
            "got {n}.",
            "fr": "donnez entre 3 et {limit} variables pour un diagramme radar (variables=[...]), "
            "reçu {n}.",
        },
        "viz.option.radar_units": {
            "en": "a radar chart draws at most {limit} units, {n} were asked for.",
            "fr": "un diagramme radar dessine {limit} unités au plus, {n} demandées.",
        },
        "viz.option.radar_constant": {
            "en": "the variable {name!r} has the same mean in every unit: it cannot be scaled.",
            "fr": "la variable {name!r} a la même moyenne dans toutes les unités : elle ne peut "
            "pas être mise à l'échelle.",
        },
    },
)


@dataclass(frozen=True)
class UnitRadarData(Result):
    """What ``unit_radar`` draws.

    Attributes
    ----------
    names
        The variables, one per spoke.
    selection
        The units drawn and how they were chosen.
    codes, labels
        Code and identifier of each unit drawn.
    scaled
        ``(n_drawn, n_variables)`` the means scaled to 0-1 across all the units (``NaN`` where the
        unit has no value).
    mean
        The means before scaling.
    low, high
        Smallest and largest mean of any unit, by variable (what 0 and 1 stand for).
    n_total
        Units of the panel.
    automatic
        Whether the call named no variables and these were chosen.
    """

    names: tuple[str, ...]
    selection: UnitSelection
    codes: np.ndarray
    labels: np.ndarray
    scaled: FloatArray
    mean: FloatArray
    low: FloatArray
    high: FloatArray
    n_total: int
    automatic: bool = False

    def to_frame(self) -> pd.DataFrame:
        """Return the scaled means of the units drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``), one column per variable.
        """
        import pandas as pd

        return pd.DataFrame(
            self.scaled, index=pd.Index(self.labels, name="unit"), columns=list(self.names)
        )


def unit_radar(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> UnitRadarData:
    """Scale the mean of each variable across the units and pick a few units to compare.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Between 3 and 12 numeric variables; when omitted, the first numeric variables that change
        over time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`, at most :data:`MAX_UNITS`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitRadarData
        The scaled means of the units drawn.

    Raises
    ------
    VizError
        If fewer than 3 or more than 12 variables, more than 6 units, or a variable has the same
        mean in every unit.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variables=variables, auto="variables", lang=lang)
    names = found.names("variables")
    if not 3 <= len(names) <= MAX_VARIABLES:
        key = "viz.option.radar_variables"
        raise VizError(message(key, lang, n=len(names), limit=MAX_VARIABLES), key=key)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    values = np.where(window.mask[:, None], found.values("variables"), np.nan)
    means = np.full((arrays.n_units, len(names)), np.nan)
    unit = arrays.unit_of_row
    for j in range(len(names)):
        seen = ~np.isnan(values[:, j])
        count = np.bincount(unit[seen], minlength=arrays.n_units)
        total = np.bincount(unit[seen], weights=values[seen, j], minlength=arrays.n_units)
        means[count > 0, j] = total[count > 0] / count[count > 0]
    low, high = np.nanmin(means, axis=0), np.nanmax(means, axis=0)
    for j in range(len(names)):
        if not high[j] > low[j]:
            key = "viz.option.radar_constant"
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
    if selection.n_shown > MAX_UNITS:
        key = "viz.option.radar_units"
        raise VizError(message(key, lang, n=selection.n_shown, limit=MAX_UNITS), key=key)
    drawn = selection.codes
    return UnitRadarData(
        names=names,
        selection=selection,
        codes=drawn.astype(np.int64),
        labels=arrays.unit_labels[drawn],
        scaled=(means[drawn] - low) / (high - low),
        mean=means[drawn],
        low=low,
        high=high,
        n_total=arrays.n_units,
        automatic=variables is None,
    )
