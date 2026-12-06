"""``pyxtviz.data.index_rebased``: each unit's variable as an index, 100 in a base period.

The value of a unit in each period divided by its own value in the base period, times 100.  A unit
whose value in the base period is missing or zero has no index and is left out (and counted).  The
trajectories of the units drawn (a reproducible sample of ``DEFAULT_SAMPLE`` among the units that
have an index, or the units asked for) are returned with the quartiles and the median of the index
of *all* the units that have one.  Whether the base is meaningful (a positive level) is the
analyst's choice: the index of a variable that changes sign is hard to read.
"""

from __future__ import annotations

from collections.abc import Sequence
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
from pyxtviz.data._common import UnitSelection, resolve_time, resolve_variables, select_units
from pyxtviz.data._grids import period_positions, unit_period_grid
from pyxtviz.data._results import Result
from pyxtviz.data._summaries import period_quantiles

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["BASE", "DEFAULT_SAMPLE", "IndexRebasedData", "index_rebased"]

register_messages(
    "viz",
    {
        "viz.option.ir_base_window": {
            "en": "base={base!r} is outside the time window.",
            "fr": "base={base!r} est en dehors de la fenêtre de temps.",
        },
        "viz.option.ir_no_base": {
            "en": "no unit of {name!r} has a value other than 0 in the base period: there is no "
            "index to draw.",
            "fr": "aucune unité de {name!r} n'a une valeur différente de 0 dans la période de "
            "base : il n'y a pas d'indice à dessiner.",
        },
    },
)

#: The value of the index in the base period.
BASE: Final = 100.0

#: Units drawn when the call does not say.
DEFAULT_SAMPLE: Final = 30


@dataclass(frozen=True)
class IndexRebasedData(Result):
    """What ``index_rebased`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    base_position
        Calendar position of the base period.
    positions
        Calendar position of each period of the window.
    selection
        The units drawn and how they were chosen.
    codes, labels
        Code and identifier of each unit drawn (the units of ``selection`` that have an index).
    index
        ``(n_drawn, n_periods)`` index of each unit drawn.
    q1, median, q3
        Quartiles of the index over all the units that have one, in each period.
    n_with_base, n_units
        Units with an index, and units of the panel observed in the window.
    """

    variable: str
    automatic: bool
    base_position: int
    positions: IntArray
    selection: UnitSelection
    codes: IntArray
    labels: np.ndarray
    index: FloatArray
    q1: FloatArray
    median: FloatArray
    q3: FloatArray
    n_with_base: int
    n_units: int

    @property
    def n_without_base(self) -> int:
        """Units left out because their value in the base period is missing or zero."""
        return self.n_units - self.n_with_base

    def to_frame(self) -> pd.DataFrame:
        """Return the index of the units drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit drawn (index ``unit``), one column per period (its position).
        """
        import pandas as pd

        return pd.DataFrame(
            self.index,
            index=pd.Index(self.labels, name="unit"),
            columns=pd.Index(self.positions, name="position"),
        )


def index_rebased(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    base: Any = None,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> IndexRebasedData:
    """Compute the index of each unit relative to its value in a base period.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    base
        The base period, as a value of the time variable (a year, a date string); default: the
        first period of the window.
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE` among the units that have an index.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    IndexRebasedData
        The index of the units drawn and the quartiles of all the units.

    Raises
    ------
    VizError
        If no variable can be chosen, the window or the base period holds no observation, or no
        unit has a usable value in the base period.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    positions = period_positions(arrays.time_index, window.mask)
    if base is None:
        base_position = int(positions[0])
    else:
        base_window = resolve_time(panel, arrays, [base], lang=lang)
        base_position = int(base_window.start)
        if not int(positions[0]) <= base_position <= int(positions[-1]):
            key = "viz.option.ir_base_window"
            raise VizError(message(key, lang, base=base), key=key)
    at_base = (arrays.time_index == base_position) & np.isfinite(y) & (y != 0)
    base_value = np.full(arrays.n_units, np.nan)
    base_value[arrays.unit_of_row[at_base]] = y[at_base]
    observed = np.zeros(arrays.n_units, dtype=bool)
    observed[arrays.unit_of_row[window.mask]] = True
    usable = np.isfinite(base_value) & observed
    if not usable.any():
        key = "viz.option.ir_no_base"
        raise VizError(message(key, lang, name=name), key=key)
    index_row = BASE * y / base_value[arrays.unit_of_row]
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=index_row,
        eligible=usable,
        lang=lang,
    )
    drawn = selection.codes[usable[selection.codes]]
    grid = unit_period_grid(
        index_row, arrays.unit_of_row, arrays.time_index, window.mask, drawn, positions
    )
    kept = window.mask & usable[arrays.unit_of_row]
    periods, bands = period_quantiles(arrays.time_index, index_row, (0.25, 0.5, 0.75), kept)
    q = np.full((positions.size, 3), np.nan)
    q[periods - int(positions[0])] = bands
    return IndexRebasedData(
        variable=name,
        automatic=found.automatic,
        base_position=base_position,
        positions=positions,
        selection=selection,
        codes=drawn,
        labels=arrays.unit_labels[drawn],
        index=grid,
        q1=q[:, 0],
        median=q[:, 1],
        q3=q[:, 2],
        n_with_base=int(usable.sum()),
        n_units=int(observed.sum()),
    )
