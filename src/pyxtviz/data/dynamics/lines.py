"""``pyxtviz.data.lines``: what the figure ``lines`` draws, computed without drawing.

The trajectory of each unit of a reproducible sample, and the mean of the variable in each period
over *all* the units of the panel (not only those drawn).  Times are calendar positions (the
``time_index`` of the arrays); the figure turns them into dates or whole numbers.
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
    period_mean,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "LinesData", "UnitLine", "lines"]

#: Units drawn when the call does not say (the ``n_units=12`` of ``pyxtpanel``'s figure).
DEFAULT_SAMPLE: Final = 12


@dataclass(frozen=True)
class UnitLine:
    """The observed values of one unit.

    Attributes
    ----------
    label
        The unit's identifier.
    code
        The unit's code in the panel (``0 .. n_units - 1``).
    positions
        Calendar positions of its observations, increasing.
    values
        The variable at those positions (``NaN`` where missing).
    """

    label: Any
    code: int
    positions: IntArray
    values: FloatArray

    def broken(self) -> tuple[IntArray, FloatArray]:
        """Return the line with a break (``NaN``) wherever a period of the calendar is missing.

        A unit that skips a period must not be drawn as if it had been observed: the segment
        across the gap is cut.

        Returns
        -------
        tuple
            ``(positions, values)`` with, before each gap, an extra point whose value is ``NaN``.
        """
        gaps = np.flatnonzero(np.diff(self.positions) > 1) + 1
        if gaps.size == 0:
            return self.positions, self.values
        return (
            np.insert(self.positions, gaps, self.positions[gaps - 1]),
            np.insert(self.values, gaps, np.nan),
        )


@dataclass(frozen=True)
class LinesData(Result):
    """What ``lines`` draws.

    Attributes
    ----------
    variable
        Name of the variable drawn (canonical, ``"D.gdp"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units drawn and how they were chosen (sample, seed, highlighted units).
    lines
        One :class:`UnitLine` per unit drawn, in unit order.
    mean_positions, mean_values
        The mean of the variable in each observed period, over all the units of the panel inside
        the time window.
    window
        The part of the calendar drawn.
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    lines: tuple[UnitLine, ...]
    mean_positions: IntArray
    mean_values: FloatArray
    window: TimeWindow

    def to_frame(self) -> pd.DataFrame:
        """Return the observed values drawn: one row per unit and period.

        Returns
        -------
        pandas.DataFrame
            Columns ``unit``, ``position`` (calendar position) and the variable.
        """
        import pandas as pd

        if not self.lines:
            return pd.DataFrame({"unit": [], "position": [], self.variable: []})
        return pd.DataFrame(
            {
                "unit": np.concatenate(
                    [np.full(line.positions.size, line.label, dtype=object) for line in self.lines]
                ),
                "position": np.concatenate([line.positions for line in self.lines]),
                self.variable: np.concatenate([line.values for line in self.lines]),
            }
        )


def lines(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> LinesData:
    """Compute the trajectories and the period mean that the figure ``lines`` draws.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term (``"D.gdp"``); when ``None`` the first numeric variable
        that changes over time is used.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    time
        The part of the calendar to draw (see :func:`pyxtviz.data._common.resolve_time`).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    LinesData
        The numbers behind the figure.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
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
    periods, average = period_mean(arrays.time_index, y, window.mask)
    return LinesData(
        variable=name,
        automatic=found.automatic,
        selection=selection,
        lines=tuple(drawn),
        mean_positions=periods,
        mean_values=average,
        window=window,
    )
