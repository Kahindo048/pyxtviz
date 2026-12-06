"""``pyxtviz.data.states``: the state of each unit in each period, like R's ``panelView``.

A grid of one row per unit and one column per period of the calendar, holding the position of the
unit's state (a value of a discrete variable) or a code for "the unit has no row" and "the value is
missing", so that a missing treatment status is never mistaken for an untreated unit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["ABSENT", "MISSING", "SORTS", "StatesData", "check_sort", "states"]

#: The orders of the units.
SORTS: Final = ("first_change", "unit")
#: Codes of the cells of the grid below zero: no row for the unit in that period, value missing.
ABSENT, MISSING = -2, -1

register_messages(
    "viz",
    {
        "viz.option.states_too_many": {
            "en": "{name!r} has {count} distinct values (limit {limit}); the map needs a "
            "discrete state, discretize it first or raise max_states.",
            "fr": "« {name} » a {count} valeurs distinctes (limite {limit}) ; la carte exige un "
            "état discret, discrétisez-la ou augmentez max_states.",
        },
        "viz.option.states_sort": {
            "en": "sort must be 'first_change' or 'unit', got {value!r}.",
            "fr": "sort doit valoir 'first_change' ou 'unit', reçu {value!r}.",
        },
        "viz.option.states_max": {
            "en": "max_states must be a positive integer, got {value!r}.",
            "fr": "max_states doit être un entier strictement positif, reçu {value!r}.",
        },
    },
)


@dataclass(frozen=True)
class StatesData(Result):
    """What ``states`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"L.d"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    grid
        ``(n_units, n_periods)`` integers, rows in the order drawn (top to bottom): ``-2`` the unit
        has no row in that period, ``-1`` it has a row but the value is missing, ``k`` the
        position of the state in ``states``.
    states
        Observed values of the variable, increasing.
    positions
        Calendar position of each column.
    order
        Unit code of each row.
    labels
        Identifier of the unit of each row.
    n_changing
        Units that take more than one state.
    """

    variable: str
    automatic: bool
    grid: IntArray
    states: np.ndarray
    positions: IntArray
    order: IntArray
    labels: np.ndarray
    n_changing: int

    def to_frame(self) -> pd.DataFrame:
        """Return the grid as a table (the codes of ``grid``).

        Returns
        -------
        pandas.DataFrame
            One row per unit in the order drawn, one column per calendar position.
        """
        import pandas as pd

        return pd.DataFrame(
            self.grid, index=pd.Index(self.labels, name="unit"), columns=self.positions
        )


def check_sort(sort: Any, max_states: Any, lang: Lang | None) -> Literal["first_change", "unit"]:
    """Check the arguments ``sort`` and ``max_states`` of the figure and return ``sort``.

    Parameters
    ----------
    sort
        Should be ``"first_change"`` or ``"unit"``.
    max_states
        Should be a positive integer.
    lang
        Language of the errors.

    Returns
    -------
    str
        ``sort``.

    Raises
    ------
    VizError
        If either argument is invalid.
    """
    if sort not in SORTS:
        raise VizError(
            message("viz.option.states_sort", lang, value=sort), key="viz.option.states_sort"
        )
    if (
        isinstance(max_states, bool)
        or not isinstance(max_states, (int, np.integer))
        or max_states < 1
    ):
        raise VizError(
            message("viz.option.states_max", lang, value=max_states), key="viz.option.states_max"
        )
    return sort


def states(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["first_change", "unit"] = "first_change",
    max_states: int = 8,
    lang: Lang | None = None,
) -> StatesData:
    """Compute the grid of states of ``variable``, units sorted by the period of their first change.

    With ``sort="first_change"`` the units that change state earliest come first and the units
    that never change come last (in unit order); with ``"unit"`` the order is the unit order.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete numeric variable (a 0/1 treatment, a regime...); when ``None`` the first
        numeric variable that changes over time is used.
    sort
        ``"first_change"`` or ``"unit"``.
    max_states
        Refuse a variable with more distinct values.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    StatesData
        The grid, the states and the order of the units.

    Raises
    ------
    VizError
        If ``sort`` or ``max_states`` is invalid, or the variable has more than ``max_states``
        distinct values.
    """
    check_sort(sort, max_states, lang)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays, name = found.arrays, found.names("variable")[0]
    x = arrays.values[:, 0]
    valid = ~np.isnan(x)
    values = np.unique(x[valid])
    if values.size > max_states:
        raise VizError(
            message(
                "viz.option.states_too_many", lang, name=name, count=values.size, limit=max_states
            ),
            stata_code=134,
            key="viz.option.states_too_many",
        )
    unit, rank = arrays.unit_of_row, arrays.time_index
    low, high = int(np.min(rank)), int(np.max(rank))
    code = np.where(valid, np.searchsorted(values, np.where(valid, x, 0.0)), MISSING)
    grid = np.full((arrays.n_units, high - low + 1), ABSENT, dtype=np.int64)
    grid[unit, rank - low] = code

    rows = np.flatnonzero(valid)
    units, first = np.unique(unit[rows], return_index=True)
    first_code = np.full(arrays.n_units, -1, dtype=np.int64)
    first_code[units] = code[rows[first]]
    moved = valid & (code != first_code[unit])
    first_change = np.full(arrays.n_units, np.iinfo(np.int64).max, dtype=np.int64)
    np.minimum.at(first_change, unit[moved], rank[moved])
    changing = first_change != np.iinfo(np.int64).max
    order = (
        np.lexsort((np.arange(arrays.n_units), first_change))
        if sort == "first_change"
        else np.arange(arrays.n_units)
    )
    return StatesData(
        variable=name,
        automatic=found.automatic,
        grid=grid[order],
        states=values,
        positions=np.arange(low, high + 1, dtype=np.int64),
        order=order.astype(np.int64),
        labels=arrays.unit_labels[order],
        n_changing=int(changing.sum()),
    )
