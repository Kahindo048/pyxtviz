"""``pyxtviz.data.unitroot_by_unit``: which units reject a unit root, one Dickey-Fuller test each.

The augmented Dickey-Fuller regression of each unit's series, run by the Fisher-type panel unit-root
test of ``pyxtpanel`` (``PanelData.unit_root(variable, test="fisher", lags=...)``), which keeps the
statistic and the p-value of every unit and combines the p-values into one statistic for the whole
panel.  A unit *rejects* the unit root at the level ``level`` when its p-value is below it (the same
decision as comparing its statistic with the critical value of that level); the units are put in
order of their statistic, the most negative (the strongest rejection) first, or in the order of the
panel.

The test is run on the units drawn (every unit up to ``DEFAULT_SAMPLE``, a reproducible sample
beyond, since one regression per unit is made): the combined statistic is that of those units, which
the figure says.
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
    UnitSelection,
    require_panel_data,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_LAGS", "DEFAULT_SAMPLE", "SORTS", "UnitrootByUnitData", "unitroot_by_unit"]

#: Units tested when the panel has more and the call does not say (every unit up to this many).
DEFAULT_SAMPLE: Final = 100

#: Lagged differences in each unit's regression when the call does not say.
DEFAULT_LAGS: Final = 1

#: The orders of the units.
SORTS: Final = ("statistic", "unit")

register_messages(
    "viz",
    {
        "viz.option.urbu_sort": {
            "en": "sort must be 'statistic' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'statistic' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.urbu_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement entre 0 et 1, reçu {level!r}.",
        },
    },
)


@dataclass(frozen=True)
class UnitrootByUnitData(Result):
    """What ``unitroot_by_unit`` draws.

    Attributes
    ----------
    variable
        Name of the variable tested.
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units tested and how they were chosen (sample, seed, highlighted units).
    labels
        Identifier of the unit of each row, in the order drawn.
    statistic, pvalue
        Dickey-Fuller t statistic and p-value of each unit.
    n_obs
        Observations used in the regression of each unit.
    lags, deterministics
        The lagged differences and the deterministic terms of the regressions (``"constant"``,
        ``"trend"`` or ``"drift"``).
    level
        Level of the decision of each unit (a unit rejects when its p-value is below it).
    combined, combined_name, combined_pvalue
        The panel statistic that combines the p-values of the units tested (Fisher's ``P`` with
        the default method), its name and its p-value.
    highlight
        Rows (positions in ``labels``) of the units to mark.
    n_untested
        Units chosen that have no statistic (a series too short for the regression): they are
        left out of the rows, and ``pyxtpanel`` counts them with a p-value of 1 in the combined
        test.
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    labels: np.ndarray
    statistic: FloatArray
    pvalue: FloatArray
    n_obs: IntArray
    lags: int
    deterministics: str
    level: float
    combined: float
    combined_name: str
    combined_pvalue: float
    highlight: IntArray
    n_untested: int

    @property
    def rejects(self) -> np.ndarray:
        """``(n_units,)`` whether each unit rejects the unit root at ``level``."""
        decided: np.ndarray = self.pvalue < self.level
        return decided

    @property
    def n_units(self) -> int:
        """Units tested."""
        return int(self.labels.size)

    @property
    def n_reject(self) -> int:
        """Units that reject the unit root at ``level``."""
        return int(self.rejects.sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the result of each unit as a table.

        Returns
        -------
        pandas.DataFrame
            One row per unit (in the order drawn): ``statistic``, ``pvalue``, ``n_obs`` and
            ``rejects``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "statistic": self.statistic,
                "pvalue": self.pvalue,
                "n_obs": self.n_obs,
                "rejects": self.rejects,
            },
            index=pd.Index(self.labels, name="unit"),
        )


def _check(sort: Any, level: Any, lang: Lang | None) -> tuple[Literal["statistic", "unit"], float]:
    """Check ``sort`` and ``level``."""
    if sort not in SORTS:
        key = "viz.option.urbu_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    ok = isinstance(level, (int, float, np.integer, np.floating)) and not isinstance(level, bool)
    if not ok or not 0.0 < float(level) < 1.0:
        key = "viz.option.urbu_level"
        raise VizError(message(key, lang, level=level), key=key)
    return ("statistic" if sort == "statistic" else "unit"), float(level)


def unitroot_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = DEFAULT_LAGS,
    deterministics: Literal["constant", "trend", "drift"] = "constant",
    level: float = 0.05,
    sort: Literal["statistic", "unit"] = "statistic",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    lang: Lang | None = None,
) -> UnitrootByUnitData:
    """Run an augmented Dickey-Fuller test on each unit and combine them.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A numeric column; when omitted, the first numeric variable that changes over time.
    lags
        Lagged differences in each regression (default 1).
    deterministics
        ``"constant"`` (default), ``"trend"`` or ``"drift"``: what the regressions include.
    level
        Level of the decision of each unit, strictly between 0 and 1 (default 0.05).
    sort
        ``"statistic"`` (default: the most negative statistic first) or ``"unit"`` (the order of
        the panel).
    units, sample, seed, highlight
        The units to test (see :func:`pyxtviz.data._common.select_units`); by default every
        unit, or a reproducible sample of :data:`DEFAULT_SAMPLE` when there are more.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitrootByUnitData
        The statistic and the p-value of each unit, and the combined test.

    Raises
    ------
    VizError
        If ``sort`` or ``level`` is invalid, ``panel`` is not a ``PanelData``, or an option of the
        units is invalid.
    DataError
        If the variable is not in the panel or not numeric, or no unit has a series long enough
        for the regression (``pyxtpanel`` says so).
    """
    order, decision_level = _check(sort, level, lang)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=arrays.values[:, 0],
        lang=lang,
    )
    whole = require_panel_data(panel, "unitroot_by_unit", lang)
    tested = whole.select(units=selection.labels.tolist()) if selection.is_partial else whole
    outcome = tested.unit_root(name, test="fisher", lags=lags, deterministics=deterministics)
    table = outcome.details
    rows = np.flatnonzero(np.isfinite(table["statistic"].to_numpy()))  # a too short series has none
    if order == "statistic":
        rows = rows[np.argsort(table["statistic"].to_numpy()[rows], kind="stable")]
    labels = np.asarray(table.index.to_numpy(dtype=object)[rows])
    position = {label: i for i, label in enumerate(labels.tolist())}
    marked = np.array(
        [
            position[unit]
            for unit in arrays.unit_labels[selection.highlight].tolist()
            if unit in position
        ],
        dtype=np.int64,
    )
    return UnitrootByUnitData(
        variable=name,
        automatic=found.automatic,
        selection=selection,
        labels=labels,
        statistic=table["statistic"].to_numpy(dtype=float)[rows],
        pvalue=table["pvalue"].to_numpy(dtype=float)[rows],
        n_obs=table["n"].to_numpy(dtype=np.int64)[rows],
        lags=int(lags),
        deterministics=str(deterministics),
        level=decision_level,
        combined=float(outcome.statistic),
        combined_name=str(outcome.statistic_name),
        combined_pvalue=float(outcome.pvalue),
        highlight=marked,
        n_untested=selection.n_shown - int(labels.size),
    )
