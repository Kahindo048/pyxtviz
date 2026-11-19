"""``pyxtviz.data.spaghetti``: every unit's trajectory, and the quartile band of all of them.

The trajectories of the units drawn (all of them up to ``DEFAULT_SAMPLE``, a reproducible sample
beyond), and in each period the first quartile, the median and the third quartile of the variable
over *all* the units of the panel inside the time window, not only those drawn.  Times are calendar
positions; the figure turns them into dates or whole numbers.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import (
    TimeWindow,
    UnitSelection,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result
from pyxtviz.data._summaries import period_quantiles
from pyxtviz.data.dynamics.lines import UnitLine

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "SpaghettiData", "spaghetti"]

#: Units drawn when the panel has more and the call does not say (every unit up to this many).
DEFAULT_SAMPLE: Final = 500


@dataclass(frozen=True)
class SpaghettiData(Result):
    """What ``spaghetti`` draws.

    Attributes
    ----------
    variable
        Name of the variable drawn (canonical, ``"D.gdp"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units drawn and how they were chosen (sample, seed, highlighted units).
    lines
        One :class:`pyxtviz.data.dynamics.lines.UnitLine` per unit drawn, in unit order.
    positions
        Calendar position of each observed period of the window.
    q1, median, q3
        The quartiles of the variable in each period, over all the units in the window (``NaN``
        where a period has no value).
    window
        The part of the calendar drawn.
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    lines: tuple[UnitLine, ...]
    positions: IntArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    window: TimeWindow

    def to_frame(self) -> pd.DataFrame:
        """Return the quartiles of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``q1``, ``median`` and ``q3``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"q1": self.q1, "median": self.median, "q3": self.q3},
            index=pd.Index(self.positions, name="position"),
        )


def spaghetti(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> SpaghettiData:
    """Compute the trajectories of the units drawn and the quartiles of all the units by period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default every unit,
        or a reproducible sample of :data:`DEFAULT_SAMPLE` when there are more.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SpaghettiData
        The trajectories and the quartile band.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    y = arrays.values[:, 0]
    window = resolve_time(panel, arrays, time, lang=lang)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(window.mask, y, np.nan),
        lang=lang,
    )
    drawn: list[UnitLine] = []
    for code in selection.codes.tolist():
        rows = slice(int(arrays.offsets[code]), int(arrays.offsets[code + 1]))
        keep = window.mask[rows]
        drawn.append(
            UnitLine(
                label=arrays.unit_labels[code],
                code=int(code),
                positions=arrays.time_index[rows][keep],
                values=y[rows][keep],
            )
        )
    periods, bands = period_quantiles(arrays.time_index, y, (0.25, 0.5, 0.75), window.mask)
    return SpaghettiData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        selection=selection,
        lines=tuple(drawn),
        positions=periods,
        q1=bands[:, 0],
        median=bands[:, 1],
        q3=bands[:, 2],
        window=window,
    )
