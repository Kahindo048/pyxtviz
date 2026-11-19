"""``pyxtviz.data.spells_gantt``: when each unit is in a given state, as a Gantt chart.

The spells come from ``PanelData.spells`` of ``pyxtpanel``: a spell is a maximal run of consecutive
calendar periods in which a unit has the same observed value, so a calendar gap or a missing value
ends it, as does a change of value.  This keeps the spells of one state (the largest value of the
variable unless the call names one) for the units drawn, and orders the rows by the first period in
the state, by the time spent in it, or as in the panel.  A spell that touches the first or the last
observation of its unit is *open*: it may go on outside what is observed, so its length is a lower
bound.  A panel with many units draws a reproducible sample of ``DEFAULT_SAMPLE``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, _as_calendar_values, resolve_variables, select_units
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "MAX_STATES", "SPELL_SORTS", "SpellsGanttData", "spells_gantt"]

#: Units drawn when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 40

#: The variable must have at most this many distinct values (a discrete state).
MAX_STATES: Final = 50

#: The orders of the rows.
SPELL_SORTS: Final = ("start", "time", "unit")

register_messages(
    "viz",
    {
        "viz.option.sg_sort": {
            "en": "sort must be 'start', 'time' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'start', 'time' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.sg_states": {
            "en": "{name!r} has {count} distinct values (limit {limit}); spells need a discrete "
            "state, such as a 0/1 indicator.",
            "fr": "« {name} » a {count} valeurs distinctes (limite {limit}) ; les épisodes "
            "exigent un état discret, comme un indicateur 0/1.",
        },
        "viz.option.sg_state": {
            "en": "state={state!r} is not a value of {name!r}; its values are {values}.",
            "fr": "state={state!r} n'est pas une valeur de « {name} » ; ses valeurs sont {values}.",
        },
        "viz.option.sg_none": {
            "en": "{name!r} is never {state} in the units drawn, so there is no spell to draw.",
            "fr": "« {name} » ne vaut jamais {state} dans les unités dessinées, il n'y a aucun "
            "épisode à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class SpellsGanttData(Result):
    """What ``spells_gantt`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    state
        The value of the variable whose spells are drawn.
    automatic_state
        Whether the call named no state and the largest value was taken.
    selection
        The units drawn and how they were chosen.
    labels
        Identifier of each row, in the order drawn.
    order
        Code of the unit of each row.
    spell_row, spell_start, spell_length
        The spells in the state: the row, the first calendar position and the number of periods.
    spell_open_start, spell_open_end
        Whether the spell starts at the first or ends at the last observation of its unit.
    periods
        Periods spent in the state by each row.
    n_spells_total, n_units_total
        Spells in the state, and units that have at least one, over the whole panel.
    """

    variable: str
    automatic: bool
    state: float
    automatic_state: bool
    selection: UnitSelection
    labels: np.ndarray
    order: IntArray
    spell_row: IntArray
    spell_start: IntArray
    spell_length: IntArray
    spell_open_start: np.ndarray
    spell_open_end: np.ndarray
    periods: IntArray
    n_spells_total: int
    n_units_total: int

    @property
    def n_units(self) -> int:
        """Units drawn."""
        return int(self.order.size)

    @property
    def n_spells(self) -> int:
        """Spells drawn."""
        return int(self.spell_row.size)

    @property
    def n_units_in_state(self) -> int:
        """Units drawn that are in the state at least once."""
        return int((self.periods > 0).sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the spells drawn.

        Returns
        -------
        pandas.DataFrame
            One row per spell: ``unit``, ``start`` (calendar position), ``length``, ``open_start``
            and ``open_end``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "unit": self.labels[self.spell_row],
                "start": self.spell_start,
                "length": self.spell_length,
                "open_start": self.spell_open_start,
                "open_end": self.spell_open_end,
            }
        )


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float, np.integer, np.floating))


def spells_gantt(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    state: float | None = None,
    sort: str = "start",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] = (),
    lang: Lang | None = None,
) -> SpellsGanttData:
    """Find the spells of a state of each unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A discrete variable (a column with at most :data:`MAX_STATES` distinct values); when
        omitted, the first numeric variable that changes over time.
    state
        The value whose spells are drawn (default: the largest value of the variable, ``1`` for a
        0/1 indicator).
    sort
        ``"start"`` (default: the earliest first period in the state first), ``"time"`` (the most
        time in the state first) or ``"unit"`` (the order of the panel).
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SpellsGanttData
        The spells of the units drawn.

    Raises
    ------
    VizError
        If ``sort`` is invalid, the variable is not discrete, ``state`` is not one of its values,
        no unit drawn is ever in the state, or a unit asked for is not in the panel.
    DataError
        If the column is not in the panel or is not numeric.
    """
    import pandas as pd

    if sort not in SPELL_SORTS:
        key = "viz.option.sg_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    y = arrays.values[:, 0]
    levels = np.unique(y[np.isfinite(y)])
    if levels.size > MAX_STATES:
        key = "viz.option.sg_states"
        raise VizError(
            message(key, lang, name=name, count=int(levels.size), limit=MAX_STATES), key=key
        )
    shown = ", ".join(f"{v:g}" for v in levels[:10]) + (", ..." if levels.size > 10 else "")
    if state is not None and not (_is_number(state) and bool(np.any(levels == state))):
        key = "viz.option.sg_state"
        raise VizError(message(key, lang, state=state, name=name, values=shown), key=key)
    chosen = float(levels[-1]) if state is None else float(state)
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
    table = panel.spells(name, max_states=MAX_STATES).spells  # type: ignore[attr-defined]
    table = table[table["state"] == chosen]
    code_of = pd.Index(arrays.unit_labels).get_indexer(table["unit"])
    codes, uniques = pd.factorize(table["start"])
    at = np.asarray(
        panel.calendar.positions_of(_as_calendar_values(panel.calendar, uniques.tolist(), lang)),
        dtype=np.int64,
    )
    start = at[codes] if len(table) else np.empty(0, dtype=np.int64)
    length = table["length"].to_numpy(dtype=np.int64)
    in_state = np.zeros(arrays.n_units, dtype=bool)
    in_state[code_of] = True
    drawn = np.isin(code_of, selection.codes)
    if not drawn.any():
        key = "viz.option.sg_none"
        raise VizError(message(key, lang, name=name, state=f"{chosen:g}"), key=key)
    time_in = np.bincount(code_of, weights=length, minlength=arrays.n_units).astype(np.int64)
    first = np.full(arrays.n_units, np.iinfo(np.int64).max, dtype=np.int64)
    np.minimum.at(first, code_of, start)
    rows = selection.codes.astype(np.int64)
    label_key = arrays.unit_labels[rows].astype(str)
    if sort == "start":
        ranking = np.lexsort((label_key, first[rows]))
    elif sort == "time":
        ranking = np.lexsort((label_key, -time_in[rows]))
    else:
        ranking = np.arange(rows.size)
    order = rows[ranking]
    row_of_unit = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_unit[order] = np.arange(order.size)
    spell_row = row_of_unit[code_of[drawn]]
    arrange = np.lexsort((start[drawn], spell_row))
    return SpellsGanttData(
        variable=name,
        automatic=found.automatic,
        state=chosen,
        automatic_state=state is None,
        selection=selection,
        labels=arrays.unit_labels[order],
        order=order,
        spell_row=spell_row[arrange],
        spell_start=start[drawn][arrange],
        spell_length=length[drawn][arrange],
        spell_open_start=table["open_start"].to_numpy(dtype=bool)[drawn][arrange],
        spell_open_end=table["open_end"].to_numpy(dtype=bool)[drawn][arrange],
        periods=time_in[order],
        n_spells_total=int(len(table)),
        n_units_total=int(in_state.sum()),
    )
