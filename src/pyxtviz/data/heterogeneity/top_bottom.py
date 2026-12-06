"""``pyxtviz.data.top_bottom``: the units at the head and at the tail of each period.

In each of a few periods (at most ``MAX_PERIODS``, evenly spread over those with at least
``2 * n`` units), the ``n`` units with the highest value of the variable (the *top*) and the ``n``
with the lowest (the *bottom*), each with its value.  Ties are broken by the order of the units.
The units that come back, at the head or at the tail, are counted (``appearances``): they are the
persistent leaders and laggards.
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

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_PERIODS", "TopBottomData", "top_bottom"]

#: Periods drawn at most.
MAX_PERIODS: Final = 8

register_messages(
    "viz",
    {
        "viz.option.tb_n": {
            "en": "n={n!r}: give a whole number of units from 1 to 20.",
            "fr": "n={n!r} : donnez un nombre entier d'unités de 1 à 20.",
        },
        "viz.option.tb_none": {
            "en": "no period has {minimum} units with a value of {name!r}: there are not enough "
            "units for a top and a bottom of {n}.",
            "fr": "aucune période n'a {minimum} unités avec une valeur de {name!r} : il n'y a pas "
            "assez d'unités pour un haut et un bas de {n}.",
        },
    },
)


@dataclass(frozen=True)
class TopBottomData(Result):
    """What ``top_bottom`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    n
        Units at the head and at the tail of each period.
    positions
        Calendar position of each period drawn.
    top_code, top_value
        ``(n, n_periods)`` code and value of the units at the head, the highest first.
    bottom_code, bottom_value
        The same for the tail, the lowest first.
    unit_labels
        Identifier of every unit of the panel (to name a code).
    appearances
        ``(n_units,)`` number of periods drawn in which each unit is at the head or the tail.
    n_ranked
        Units ranked in each period drawn.
    n_periods
        Periods with enough units (before keeping ``MAX_PERIODS``).
    """

    variable: str
    automatic: bool
    n: int
    positions: IntArray
    top_code: IntArray
    top_value: FloatArray
    bottom_code: IntArray
    bottom_value: FloatArray
    unit_labels: np.ndarray
    appearances: IntArray
    n_ranked: IntArray
    n_periods: int

    def to_frame(self) -> pd.DataFrame:
        """Return the head and the tail of each period.

        Returns
        -------
        pandas.DataFrame
            One row per unit at the head or the tail: ``position``, ``side`` (``"top"`` or
            ``"bottom"``), ``rank`` (1 is the most extreme), ``unit`` and ``value``.
        """
        import pandas as pd

        rows = [
            (int(position), side, r + 1, self.unit_labels[codes[r, j]], values[r, j])
            for side, codes, values in (
                ("top", self.top_code, self.top_value),
                ("bottom", self.bottom_code, self.bottom_value),
            )
            for j, position in enumerate(self.positions)
            for r in range(codes.shape[0])
        ]
        return pd.DataFrame(rows, columns=["position", "side", "rank", "unit", "value"])


def top_bottom(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = 5,
    time: Any = None,
    lang: Lang | None = None,
) -> TopBottomData:
    """Find the units with the highest and the lowest values in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units at the head and at the tail, from 1 to 20 (default 5).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TopBottomData
        The head and the tail of each period drawn.

    Raises
    ------
    VizError
        If ``n`` is not a whole number from 1 to 20, or no period has ``2 * n`` units.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or not 1 <= n <= 20:
        key = "viz.option.tb_n"
        raise VizError(message(key, lang, n=n), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    rows = np.flatnonzero(keep)
    periods, code = np.unique(arrays.time_index[rows], return_inverse=True)
    counts = np.bincount(code, minlength=periods.size)
    enough = np.flatnonzero(counts >= 2 * n)
    if enough.size == 0:
        key = "viz.option.tb_none"
        raise VizError(message(key, lang, minimum=2 * int(n), name=name, n=int(n)), key=key)
    shown = (
        enough
        if enough.size <= MAX_PERIODS
        else enough[np.round(np.linspace(0, enough.size - 1, MAX_PERIODS)).astype(np.int64)]
    )
    top_code = np.empty((int(n), shown.size), dtype=np.int64)
    bottom_code = np.empty((int(n), shown.size), dtype=np.int64)
    top_value = np.empty((int(n), shown.size))
    bottom_value = np.empty((int(n), shown.size))
    for j, g in enumerate(shown):
        in_period = rows[code == g]
        order = np.argsort(y[in_period], kind="stable")  # the lowest first; ties by unit order
        low, high = in_period[order[: int(n)]], in_period[order[::-1][: int(n)]]
        top_code[:, j], top_value[:, j] = arrays.unit_of_row[high], y[high]
        bottom_code[:, j], bottom_value[:, j] = arrays.unit_of_row[low], y[low]
    appearances = np.zeros(arrays.n_units, dtype=np.int64)
    for j in range(shown.size):
        for unit in np.unique(np.concatenate([top_code[:, j], bottom_code[:, j]])):
            appearances[unit] += 1
    return TopBottomData(
        variable=name,
        automatic=found.automatic,
        n=int(n),
        positions=periods[shown].astype(np.int64),
        top_code=top_code,
        top_value=top_value,
        bottom_code=bottom_code,
        bottom_value=bottom_value,
        unit_labels=arrays.unit_labels,
        appearances=appearances,
        n_ranked=counts[shown].astype(np.int64),
        n_periods=int(enough.size),
    )
