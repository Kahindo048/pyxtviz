"""``pyxtviz.data.composition_stacked``: how the total of a variable is split among groups.

In each period, the sum of the variable over the units of each group of a column (``by``): the parts
of a total.  With ``share=True`` each period is divided by its total, so the parts sum to 1 and the
figure shows the *composition*; otherwise the parts add up to the total of the period and the figure
shows its *level* as well.  The variable must not be negative (a part of a total cannot be).  More
than ``MAX_GROUPS`` groups are not told apart: the heaviest are kept and the others gathered in one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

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
from pyxtviz.data._common import resolve_by, resolve_time, resolve_variables
from pyxtviz.data._grids import period_positions
from pyxtviz.data._groups import MAX_GROUPS, pool_groups
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_GROUPS", "CompositionStackedData", "composition_stacked"]

register_messages(
    "viz",
    {
        "viz.option.cs_negative": {
            "en": "the variable {name!r} has {n} negative value(s): the parts of a total cannot be "
            "negative.",
            "fr": "la variable {name!r} a {n} valeur(s) négative(s) : les parts d'un total ne "
            "peuvent pas être négatives.",
        },
        "viz.option.cs_zero": {
            "en": "the total of {name!r} is zero in the whole window: there is nothing to split.",
            "fr": "le total de {name!r} est nul sur toute la fenêtre : il n'y a rien à répartir.",
        },
    },
)


@dataclass(frozen=True)
class CompositionStackedData(Result):
    """What ``composition_stacked`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    by
        The column that defines the groups.
    labels
        The value of each group, ``None`` for the group that gathers the others.
    pooled
        Number of groups gathered in the last one.
    positions
        Calendar position of each period of the window.
    total
        ``(n_groups, n_periods)`` sum of the variable in each group and period.
    share
        Whether the parts were divided by the total of their period.
    n_units
        ``(n_groups,)`` units that contribute to each group.
    """

    variable: str
    automatic: bool
    by: str
    labels: tuple[Any, ...]
    pooled: int
    positions: IntArray
    total: FloatArray
    share: bool
    n_units: IntArray

    @property
    def parts(self) -> FloatArray:
        """The values drawn: the totals, or their shares of the total of the period."""
        if not self.share:
            return self.total
        whole = self.total.sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            shares: FloatArray = np.where(whole > 0, self.total / whole, np.nan)
        return shares

    def to_frame(self) -> pd.DataFrame:
        """Return the parts drawn.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``), one column per group.
        """
        import pandas as pd

        names = ["other" if label is None else str(label) for label in self.labels]
        return pd.DataFrame(
            self.parts.T, index=pd.Index(self.positions, name="position"), columns=names
        )


def composition_stacked(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    by: str | None = None,
    share: bool = False,
    time: Any = None,
    lang: Lang | None = None,
) -> CompositionStackedData:
    """Sum a variable over the groups of a column, period by period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (not negative); when omitted, the first numeric variable
        that changes over time.
    by
        Required: the column that defines the groups.
    share
        Divide each period by its total (default ``False``).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CompositionStackedData
        The part of each group in each period.

    Raises
    ------
    VizError
        If ``by`` is missing, the variable has negative values, or its total is zero.
    DataError
        If a column is not in the panel or the variable is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    grouping = resolve_by(panel, arrays, by, constant_within_unit=False, lang=lang)
    if grouping is None:
        key = "viz.option.required"
        raise VizError(message(key, lang, option="by"), key=key)
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    usable = window.mask & np.isfinite(y) & (grouping.row_codes >= 0)
    negative = int((y[usable] < 0).sum())
    if negative:
        key = "viz.option.cs_negative"
        raise VizError(message(key, lang, name=name, n=negative), key=key)
    weight = np.bincount(grouping.row_codes[usable], weights=y[usable], minlength=grouping.n_groups)
    pooled = pool_groups(grouping, weight, limit=MAX_GROUPS)
    if pooled is None:
        key = "viz.option.cs_zero"
        raise VizError(message(key, lang, name=name), key=key)
    positions = period_positions(arrays.time_index, usable)
    slot = pooled.of(grouping.row_codes)
    total = np.zeros((pooled.n_slots, positions.size))
    rows = usable & (slot >= 0)
    np.add.at(total, (slot[rows], arrays.time_index[rows] - int(positions[0])), y[rows])
    n_units = np.array(
        [np.unique(arrays.unit_of_row[rows & (slot == g)]).size for g in range(pooled.n_slots)],
        dtype=np.int64,
    )
    return CompositionStackedData(
        variable=name,
        automatic=found.automatic,
        by=grouping.name,
        labels=pooled.labels,
        pooled=pooled.pooled,
        positions=positions,
        total=total,
        share=bool(share),
        n_units=n_units,
    )
