"""``pyxtviz.data.treemap_share``: the weight of each unit, or group, in the total of a period.

In one period (``period``; default the last period with values), the value of the variable of each
unit as a share of the total over the units (the variable must not be negative).  The shares are
laid out as a treemap: a rectangle for each unit, with an area proportional to its share.  With
``by`` the units are first gathered by the groups of a column (a region, a sector) and the
rectangles of a group are laid out inside the rectangle of the group.  At most ``MAX_UNITS``
rectangles are kept (the largest ones); the rest of each group (or of the panel) is one rectangle
"others".
"""

from __future__ import annotations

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
from pyxtviz.data._common import resolve_by, resolve_time, resolve_variables
from pyxtviz.data._groups import MAX_GROUPS, pool_groups
from pyxtviz.data._results import Result
from pyxtviz.data._treemap import squarify

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_UNITS", "TreemapShareData", "treemap_share"]

#: Rectangles of units kept at most (the largest).
MAX_UNITS: Final = 40

register_messages(
    "viz",
    {
        "viz.option.tm_negative": {
            "en": "the variable {name!r} has {n} negative value(s) in the period: a share of a "
            "total cannot be negative.",
            "fr": "la variable {name!r} a {n} valeur(s) négative(s) dans la période : une part "
            "d'un total ne peut pas être négative.",
        },
        "viz.option.tm_empty": {
            "en": "the total of {name!r} is zero in the period: there is nothing to split.",
            "fr": "le total de {name!r} est nul dans la période : il n'y a rien à répartir.",
        },
    },
)


@dataclass(frozen=True)
class TreemapShareData(Result):
    """What ``treemap_share`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    position
        Calendar position of the period.
    by
        The column that defines the groups, or ``None``.
    group_labels
        The value of each group drawn (``None`` for the group that gathers the others, and a single
        ``None`` entry when there is no ``by``).
    group_pooled
        Number of groups gathered in the last one.
    rectangles
        ``(n, 4)`` ``x``, ``y``, ``width``, ``height`` of each rectangle in the unit square.
    names
        Name of each rectangle (a unit, or ``"others"`` as ``None``).
    group
        Group slot of each rectangle.
    value, share
        Value of each rectangle and its share of the total.
    group_rectangles
        ``(n_groups, 4)`` rectangle of each group (the whole square without ``by``).
    group_share
        Share of the total of each group.
    total
        Total of the variable over the units of the period.
    n_units
        Units with a value in the period.
    """

    variable: str
    automatic: bool
    position: int
    by: str | None
    group_labels: tuple[Any, ...]
    group_pooled: int
    rectangles: FloatArray
    names: tuple[Any, ...]
    group: np.ndarray
    value: FloatArray
    share: FloatArray
    group_rectangles: FloatArray
    group_share: FloatArray
    total: float
    n_units: int

    def to_frame(self) -> pd.DataFrame:
        """Return the rectangles of the treemap.

        Returns
        -------
        pandas.DataFrame
            One row per rectangle: ``name`` (``"others"`` for the gathered rest), ``group``,
            ``value`` and ``share``.
        """
        import pandas as pd

        groups = [
            "other" if self.group_labels[g] is None and self.by else self.group_labels[g]
            for g in self.group
        ]
        return pd.DataFrame(
            {
                "name": ["others" if n is None else n for n in self.names],
                "group": groups,
                "value": self.value,
                "share": self.share,
            }
        )


def treemap_share(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    period: Any = None,
    time: Any = None,
    lang: Lang | None = None,
) -> TreemapShareData:
    """Lay out the share of each unit, or group, in the total of one period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    by
        Optional column that defines groups (constant within each unit).
    period
        The period, as a value of the time variable (a year, a date); default: the last period of
        the window that has a value.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TreemapShareData
        The rectangles and the shares.

    Raises
    ------
    VizError
        If the variable has negative values or a zero total in the period, or ``by`` varies within
        a unit.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    if period is None:
        has = window.mask & np.isfinite(y)
        position = int(np.max(arrays.time_index[has]))
    else:
        position = int(resolve_time(panel, arrays, [period], lang=lang).start)
    rows = np.flatnonzero((arrays.time_index == position) & np.isfinite(y))
    values = y[rows]
    negative = int((values < 0).sum())
    if negative:
        key = "viz.option.tm_negative"
        raise VizError(message(key, lang, name=name, n=negative), key=key)
    keep = values > 0
    rows, values = rows[keep], values[keep]
    if values.size == 0:
        key = "viz.option.tm_empty"
        raise VizError(message(key, lang, name=name), key=key)
    units = arrays.unit_labels[arrays.unit_of_row[rows]]
    grouping = resolve_by(panel, arrays, by, lang=lang)
    if grouping is None or grouping.unit_codes is None:
        slot = np.zeros(values.size, dtype=np.int64)
        labels: tuple[Any, ...] = (None,)
        pooled_count = 0
        n_slots = 1
    else:
        group_of_row = grouping.unit_codes[arrays.unit_of_row[rows]]
        grouped = group_of_row >= 0  # a unit with no value of ``by`` has no place in a group
        values, units, group_of_row = values[grouped], units[grouped], group_of_row[grouped]
        weight = np.bincount(group_of_row, weights=values, minlength=grouping.n_groups)
        pooled = pool_groups(grouping, weight, limit=MAX_GROUPS)
        if pooled is None:
            key = "viz.option.tm_empty"
            raise VizError(message(key, lang, name=name), key=key)
        slot = pooled.of(group_of_row)
        labels, pooled_count, n_slots = pooled.labels, pooled.pooled, pooled.n_slots
    total = float(values.sum())
    group_value = np.bincount(slot, weights=values, minlength=n_slots)
    live = np.flatnonzero(group_value > 0)
    order = live[np.argsort(-group_value[live], kind="stable")]
    group_rects = np.zeros((n_slots, 4))
    group_rects[order] = squarify(group_value[order])
    rects: list[FloatArray] = []
    names: list[Any] = []
    slots: list[int] = []
    vals: list[float] = []
    per_group = max(2, MAX_UNITS // max(len(order), 1))
    for g in order:
        members = np.flatnonzero(slot == g)
        members = members[np.argsort(-values[members], kind="stable")]
        kept = members[: per_group - 1] if members.size > per_group else members
        rest = members[kept.size :]
        sizes = list(values[kept]) + ([float(values[rest].sum())] if rest.size else [])
        gx, gy, gw, gh = group_rects[g]
        boxes = squarify(np.array(sizes), gx, gy, gw, gh)
        rects.extend(boxes)
        names.extend([units[m] for m in kept] + ([None] if rest.size else []))
        slots.extend([int(g)] * len(sizes))
        vals.extend(sizes)
    value = np.array(vals)
    return TreemapShareData(
        variable=name,
        automatic=found.automatic,
        position=position,
        by=grouping.name if grouping is not None else None,
        group_labels=labels,
        group_pooled=pooled_count,
        rectangles=np.array(rects),
        names=tuple(names),
        group=np.array(slots, dtype=np.int64),
        value=value,
        share=value / total,
        group_rectangles=group_rects,
        group_share=group_value / total,
        total=total,
        n_units=int(values.size),
    )
