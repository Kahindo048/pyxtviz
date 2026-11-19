"""``pyxtviz.data.small_multiples``: the trajectory of each unit, one panel per unit.

The trajectories of the units drawn, in the order of the panels, and the mean of the variable in
each period over *all* the units of the panel inside the time window (drawn behind each panel as a
reference).  The units are put in order of their label, or of their mean (highest first).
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
from pyxtviz.data._common import (
    TimeWindow,
    UnitSelection,
    period_mean,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result
from pyxtviz.data.dynamics.lines import UnitLine

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "SORTS", "SmallMultiplesData", "check_sort", "small_multiples"]

#: Panels drawn when the panel has more units and the call does not say (four rows of four).
DEFAULT_SAMPLE: Final = 16

#: The orders of the panels.
SORTS: Final = ("unit", "mean")

register_messages(
    "viz",
    {
        "viz.option.sm_sort": {
            "en": "sort must be 'unit' or 'mean', got {sort!r}.",
            "fr": "sort doit valoir 'unit' ou 'mean', reçu {sort!r}.",
        },
    },
)


@dataclass(frozen=True)
class SmallMultiplesData(Result):
    """What ``small_multiples`` draws.

    Attributes
    ----------
    variable
        Name of the variable drawn (canonical, ``"D.gdp"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units drawn and how they were chosen.
    lines
        One :class:`pyxtviz.data.dynamics.lines.UnitLine` per panel, in the order of the panels.
    mean_positions, mean_values
        The mean of the variable in each observed period over all the units of the window.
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
        """Return the observed values of the panels: one row per unit and period.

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


def check_sort(sort: Any, lang: Lang | None) -> Literal["unit", "mean"]:
    """Check the argument ``sort`` and return it.

    Parameters
    ----------
    sort
        Should be ``"unit"`` or ``"mean"``.
    lang
        Language of the error.

    Returns
    -------
    str
        The order of the panels.

    Raises
    ------
    VizError
        If ``sort`` is neither.
    """
    if sort == "unit":
        return "unit"
    if sort == "mean":
        return "mean"
    raise VizError(message("viz.option.sm_sort", lang, sort=sort), key="viz.option.sm_sort")


def small_multiples(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    sort: Literal["unit", "mean"] = "unit",
    lang: Lang | None = None,
) -> SmallMultiplesData:
    """Compute the trajectories of the units drawn, one per panel, and the mean of all the units.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE`.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    sort
        ``"unit"`` (the order of the panel, default) or ``"mean"`` (highest mean of the variable
        first).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    SmallMultiplesData
        The trajectories in the order of the panels.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If the variable is not in the panel or is not numeric.
    """
    order = check_sort(sort, lang)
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
    if order == "mean":
        drawn.sort(
            key=lambda line: (
                -(np.nanmean(line.values) if np.isfinite(line.values).any() else -np.inf)
            )
        )
    periods, average = period_mean(arrays.time_index, y, window.mask)
    return SmallMultiplesData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        selection=selection,
        lines=tuple(drawn),
        mean_positions=periods,
        mean_values=average,
        window=window,
    )
