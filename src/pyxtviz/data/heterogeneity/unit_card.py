"""``pyxtviz.data.unit_card``: the card of one unit: its trajectory, its place and its gaps.

Three things about one unit (``unit``, a label of the panel):

* its **trajectory** of the variable, with the quartiles of all the units in each period around it;
* its **position** among the units: its mean over the window against the means of all the units
  (``percentile`` is the share of the units with a smaller mean, ties counting half);
* its **gaps**: for each numeric variable of the panel (at most ``MAX_VARIABLES``), the share of the
  periods between its first and its last observation in which the variable has no value (the row is
  absent or the value is missing).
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
from pyxtviz.data._summaries import period_quantiles

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["BINS", "MAX_VARIABLES", "UnitCardData", "unit_card"]

#: Bins of the histogram of the means of the units.
BINS: Final = 25

#: Variables whose gaps are drawn at most (the first ones of the panel).
MAX_VARIABLES: Final = 12

register_messages(
    "viz",
    {
        "viz.option.card_unit": {
            "en": "unit={unit!r} is not a unit of the panel (units are labelled like {labels}).",
            "fr": "unit={unit!r} n'est pas une unité du panel (les unités sont nommées comme "
            "{labels}).",
        },
        "viz.option.card_empty": {
            "en": "the unit {unit!r} has no value of {name!r} in the window: there is nothing to "
            "draw.",
            "fr": "l'unité {unit!r} n'a aucune valeur de {name!r} dans la fenêtre : il n'y a rien "
            "à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class UnitCardData(Result):
    """What ``unit_card`` draws.

    Attributes
    ----------
    unit
        Label of the unit.
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period in which the unit has a value.
    values
        The unit's value in each of those periods.
    band_positions, q1, median, q3
        The quartiles of all the units in each period (the periods of the window).
    mean
        The unit's mean over the window.
    percentile
        Share of the units whose mean is below the unit's (0 to 1; ties count half).
    edges, counts
        Histogram of the means of all the units.
    missing_names
        The variables whose gaps are measured.
    missing_share, missing_count
        For each of them, the share and the number of periods in the span of the unit in which it
        has no value.
    span
        Calendar periods from the first to the last row of the unit in the window.
    n_rows
        Rows of the unit in the window.
    n_units
        Units of the panel with a mean of the variable.
    """

    unit: Any
    variable: str
    automatic: bool
    positions: IntArray
    values: FloatArray
    band_positions: IntArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    mean: float
    percentile: float
    edges: FloatArray
    counts: IntArray
    missing_names: tuple[str, ...]
    missing_share: FloatArray
    missing_count: IntArray
    span: int
    n_rows: int
    n_units: int

    def to_frame(self) -> pd.DataFrame:
        """Return the gaps of the unit by variable.

        Returns
        -------
        pandas.DataFrame
            One row per variable (index ``variable``): ``missing`` periods and their ``share``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"missing": self.missing_count, "share": self.missing_share},
            index=pd.Index(list(self.missing_names), name="variable"),
        )


def unit_card(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    unit: Any = None,
    time: Any = None,
    lang: Lang | None = None,
) -> UnitCardData:
    """Collect the trajectory, the position and the gaps of one unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    unit
        Required: the label of the unit.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitCardData
        What the card shows.

    Raises
    ------
    VizError
        If ``unit`` is not given or not in the panel, or the unit has no value in the window.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if unit is None:
        key = "viz.option.required"
        raise VizError(message(key, lang, option="unit"), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    where = np.flatnonzero(arrays.unit_labels == unit)
    if where.size == 0:
        key = "viz.option.card_unit"
        examples = ", ".join(repr(u) for u in arrays.unit_labels[:3].tolist())
        raise VizError(message(key, lang, unit=unit, labels=examples), key=key)
    code = int(where[0])
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    mine = arrays.unit_of_row == code
    own = mine & window.mask & np.isfinite(y)
    if not own.any():
        key = "viz.option.card_empty"
        raise VizError(message(key, lang, unit=unit, name=name), key=key)
    everyone = window.mask & np.isfinite(y)
    periods, bands = period_quantiles(arrays.time_index, y, (0.25, 0.5, 0.75), everyone)
    count = np.bincount(arrays.unit_of_row[everyone], minlength=arrays.n_units)
    total = np.bincount(arrays.unit_of_row[everyone], weights=y[everyone], minlength=arrays.n_units)
    has = count > 0
    means = total[has] / count[has]
    mean = float(total[code] / count[code])
    percentile = float((np.sum(means < mean) + 0.5 * np.sum(means == mean)) / means.size)
    low, high = float(np.min(means)), float(np.max(means))
    if not high > low:
        low, high = low - 0.5, high + 0.5
    edges = np.linspace(low, high, BINS + 1)
    counts, _ = np.histogram(means, bins=edges)
    span_rows = mine & window.mask
    first = int(np.min(arrays.time_index[span_rows]))
    last = int(np.max(arrays.time_index[span_rows]))
    span = last - first + 1
    names = tuple(panel.numeric_names)[:MAX_VARIABLES]
    other = panel.arrays(list(names)) if names else None
    missing = np.zeros(len(names), dtype=np.int64)
    if other is not None:
        rows = np.flatnonzero((other.unit_of_row == code) & window.mask)
        present = np.zeros((len(names), span), dtype=bool)
        columns = other.time_index[rows] - first
        for j in range(len(names)):
            ok = np.isfinite(other.values[rows, j])
            present[j, columns[ok]] = True
        missing = (span - present.sum(axis=1)).astype(np.int64)
    return UnitCardData(
        unit=arrays.unit_labels[code],
        variable=name,
        automatic=found.automatic,
        positions=arrays.time_index[own].astype(np.int64),
        values=y[own],
        band_positions=periods.astype(np.int64),
        q1=bands[:, 0],
        median=bands[:, 1],
        q3=bands[:, 2],
        mean=mean,
        percentile=percentile,
        edges=edges,
        counts=counts.astype(np.int64),
        missing_names=names,
        missing_share=missing / span,
        missing_count=missing,
        span=span,
        n_rows=int(span_rows.sum()),
        n_units=int(has.sum()),
    )
