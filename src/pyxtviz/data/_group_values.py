"""The values of a variable in each group of a column, to compare groups (layer 3).

The groups come from the option ``by``: a column of the panel (a region, a sector) or the time
variable itself (``by="year"``: each period is a group, which compares periods).  A group is a set
of rows, not of units, so ``by`` may change within a unit.  Rows with no value of the variable or
no group are left out; more than ``limit`` groups are not told apart, the heaviest are kept and the
others gathered in one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang, message

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_by, resolve_time, resolve_variables
from pyxtviz.data._groups import MAX_GROUPS, pool_groups

__all__ = ["GroupSamples", "group_samples"]


@dataclass(frozen=True)
class GroupSamples:
    """The values of the variable in each group drawn.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    by
        The column that defines the groups.
    labels
        The value of each group drawn, ``None`` for the group that gathers the others.
    pooled
        Number of groups gathered in the last one.
    values
        The sorted values of each group (no ``NaN``).
    n_units
        Units that contribute to each group.
    """

    variable: str
    automatic: bool
    by: str
    labels: tuple[Any, ...]
    pooled: int
    values: tuple[FloatArray, ...]
    n_units: IntArray

    @property
    def n_groups(self) -> int:
        """Groups drawn."""
        return len(self.labels)


def group_samples(
    panel: ExtendedPanelLike,
    variable: str | None,
    by: str | None,
    time: Any,
    *,
    limit: int = MAX_GROUPS,
    lang: Lang | None = None,
) -> GroupSamples:
    """Split the values of a variable by the groups of a column.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    by
        Required: the column (or index level) that defines the groups.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    limit
        Most groups told apart.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    GroupSamples
        The sorted values of each group.

    Raises
    ------
    VizError
        If ``by`` is missing, or no group has a value of the variable in the window.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    grouping = resolve_by(panel, arrays, by, constant_within_unit=False, lang=lang)
    if grouping is None:
        key = "viz.option.required"
        raise VizError(message(key, lang, option="by"), key=key)
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    usable = window.mask & (grouping.row_codes >= 0) & np.isfinite(y)
    weight = np.bincount(grouping.row_codes[usable], minlength=grouping.n_groups)
    pooled = pool_groups(grouping, weight, limit=limit)
    if pooled is None:
        key = "viz.option.variable_empty"
        raise VizError(message(key, lang, name=found.names("variable")[0]), key=key)
    slot = pooled.of(grouping.row_codes)
    values = []
    n_units = np.zeros(pooled.n_slots, dtype=np.int64)
    for g in range(pooled.n_slots):
        rows = usable & (slot == g)
        values.append(np.sort(y[rows]))
        n_units[g] = np.unique(arrays.unit_of_row[rows]).size
    return GroupSamples(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        by=grouping.name,
        labels=pooled.labels,
        pooled=pooled.pooled,
        values=tuple(values),
        n_units=n_units,
    )
