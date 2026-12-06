"""``pyxtviz.data.sorted_dot_plot``: where each unit stood in two periods, sorted (dumbbell chart).

The value of the variable of each unit in a first and in a last period (``periods``: two values of
the time variable; default the first and the last period of the window that most units have).  Only
units observed in both are drawn; they are sorted by their value in the last period, in the first
one, or by the change between the two (``sort``).  A panel with many units draws a reproducible
sample of ``DEFAULT_SAMPLE`` of them, or the units asked for.
"""

from __future__ import annotations

from collections.abc import Sequence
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
from pyxtviz.data._common import UnitSelection, resolve_time, resolve_variables, select_units
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "SORTS", "SortedDotPlotData", "sorted_dot_plot"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 30

#: The values of ``sort``.
SORTS: Final = ("end", "start", "change")

register_messages(
    "viz",
    {
        "viz.option.sdp_sort": {
            "en": "sort must be 'end', 'start' or 'change', got {sort!r}.",
            "fr": "sort doit valoir 'end', 'start' ou 'change', reçu {sort!r}.",
        },
        "viz.option.sdp_periods": {
            "en": "periods must be two different periods of the time variable, got {periods!r}.",
            "fr": "periods doit être deux périodes différentes de la variable de temps, reçu "
            "{periods!r}.",
        },
        "viz.option.sdp_none": {
            "en": "no unit has a value of {name!r} in both periods: there is nothing to compare.",
            "fr": "aucune unité n'a une valeur de {name!r} dans les deux périodes : il n'y a rien "
            "à comparer.",
        },
    },
)


@dataclass(frozen=True)
class SortedDotPlotData(Result):
    """What ``sorted_dot_plot`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of the first and the last period.
    selection
        The units drawn and how they were chosen.
    codes, labels
        Code and identifier of each unit drawn, in the order of the rows (first row at the top).
    start, end, change
        The value in the first period, in the last one, and their difference.
    sort
        How the rows are ordered.
    n_both, n_units
        Units with a value in both periods, and units of the panel.
    """

    variable: str
    automatic: bool
    positions: IntArray
    selection: UnitSelection
    codes: IntArray
    labels: np.ndarray
    start: FloatArray
    end: FloatArray
    sort: str
    n_both: int
    n_units: int

    @property
    def change(self) -> FloatArray:
        """The difference between the last and the first value of each unit drawn."""
        difference: FloatArray = self.end - self.start
        return difference

    def to_frame(self) -> pd.DataFrame:
        """Return the two values of each unit drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``start``, ``end`` and ``change``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"start": self.start, "end": self.end, "change": self.change},
            index=pd.Index(self.labels, name="unit"),
        )


def sorted_dot_plot(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    periods: Sequence[Any] | None = None,
    sort: Literal["end", "start", "change"] = "end",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> SortedDotPlotData:
    """Compare the value of each unit in two periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    periods
        Two different values of the time variable to compare; default: the first and the last
        period of the window.
    sort
        ``"end"`` (default), ``"start"`` or ``"change"``: how the units are ordered.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE` among the units that have both values.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SortedDotPlotData
        The two values of each unit drawn.

    Raises
    ------
    VizError
        If ``sort`` is unknown, ``periods`` is not two different periods, or no unit has a value in
        both.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if sort not in SORTS:
        key = "viz.option.sdp_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    if periods is None:
        seen = window.mask & np.isfinite(y)
        counts = np.bincount(arrays.time_index[seen])
        full = np.flatnonzero(counts >= max(1, int(0.5 * np.max(counts))))
        first, last = int(full[0]), int(full[-1])
    else:
        if not isinstance(periods, (list, tuple)) or len(periods) != 2:
            key = "viz.option.sdp_periods"
            raise VizError(message(key, lang, periods=periods), key=key)
        first = int(resolve_time(panel, arrays, [periods[0]], lang=lang).start)
        last = int(resolve_time(panel, arrays, [periods[1]], lang=lang).start)
        if first == last:
            key = "viz.option.sdp_periods"
            raise VizError(message(key, lang, periods=periods), key=key)
    start_value = np.full(arrays.n_units, np.nan)
    end_value = np.full(arrays.n_units, np.nan)
    at_first = (arrays.time_index == first) & np.isfinite(y)
    at_last = (arrays.time_index == last) & np.isfinite(y)
    start_value[arrays.unit_of_row[at_first]] = y[at_first]
    end_value[arrays.unit_of_row[at_last]] = y[at_last]
    both = np.isfinite(start_value) & np.isfinite(end_value)
    if not both.any():
        key = "viz.option.sdp_none"
        raise VizError(message(key, lang, name=name), key=key)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(arrays.time_index == last, y, np.nan),
        eligible=both,
        lang=lang,
    )
    codes = selection.codes[both[selection.codes]]
    key_values = {"end": end_value, "start": start_value, "change": end_value - start_value}[sort]
    codes = codes[np.argsort(-key_values[codes], kind="stable")]
    return SortedDotPlotData(
        variable=name,
        automatic=found.automatic,
        positions=np.array([first, last], dtype=np.int64),
        selection=selection,
        codes=codes.astype(np.int64),
        labels=arrays.unit_labels[codes],
        start=start_value[codes],
        end=end_value[codes],
        sort=str(sort),
        n_both=int(both.sum()),
        n_units=arrays.n_units,
    )
