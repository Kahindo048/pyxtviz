"""``pyxtviz.data.level_shifts``: where a unit jumps, and which units dominate the variation.

Two views of ``pyxtpanel.PanelData.level_shifts``, which scores in each unit the change of level
between the ``window`` periods before and after each date (a robust score, in units of the spread
of the unit) and gives each unit its share of the total within sum of squares:

* the units whose largest score exceeds ``threshold`` (*flagged*): the size of their shift and the
  first period after it;
* the units that weigh most in the within variation (``within_share``), those whose share is at
  least ``influence`` times the average share being *influential*.

Only the ``MAX_UNITS`` largest of each view are kept; the totals count them all.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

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
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_UNITS", "LevelShiftsData", "level_shifts"]

#: Units kept in each view.
MAX_UNITS: Final = 15

register_messages(
    "viz",
    {
        "viz.option.ls_window": {
            "en": "window={window!r}: give a whole number of periods, at least 2.",
            "fr": "window={window!r} : donnez un nombre entier de périodes, au moins 2.",
        },
        "viz.option.ls_number": {
            "en": "{option}={value!r}: give a positive number.",
            "fr": "{option}={value!r} : donnez un nombre positif.",
        },
        "viz.option.ls_none": {
            "en": "no unit of {name!r} has enough observations (2 x {window}) to be scored.",
            "fr": "aucune unité de {name!r} n'a assez d'observations (2 x {window}) pour être "
            "notée.",
        },
    },
)


@dataclass(frozen=True)
class LevelShiftsData(Result):
    """What ``level_shifts`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    window, threshold, influence
        The specification.
    share_labels, share, influential
        The units that weigh most in the within variation (largest first): label, share of the
        within sum of squares, and whether it is at least ``influence`` times the average share.
    shift_labels, shift, shift_period, shift_score
        The flagged units with the largest shifts (largest absolute shift first): label, signed
        change of level, calendar position of the first period after it and absolute score.
    n_scored, n_flagged, n_influential
        Units scored, flagged and influential (all of them, not only the ones kept).
    """

    variable: str
    automatic: bool
    window: int
    threshold: float
    influence: float
    share_labels: np.ndarray
    share: FloatArray
    influential: np.ndarray
    shift_labels: np.ndarray
    shift: FloatArray
    shift_period: IntArray
    shift_score: FloatArray
    n_scored: int
    n_flagged: int
    n_influential: int

    def to_frame(self) -> pd.DataFrame:
        """Return the units that weigh most in the within variation.

        Returns
        -------
        pandas.DataFrame
            One row per unit kept (index ``unit``): ``within_share`` and ``influential``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"within_share": self.share, "influential": self.influential},
            index=pd.Index(self.share_labels, name="unit"),
        )


def _positions(panel: ExtendedPanelLike, values: pd.Series) -> IntArray:
    """Return the calendar position of each period value (a year, a date) ``pyxtpanel`` gave."""
    import pandas as pd

    if values.empty:
        return np.zeros(0, dtype=np.int64)
    positions: IntArray = np.asarray(panel.calendar.positions_of(pd.Index(values)), dtype=np.int64)
    return positions


def level_shifts(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    window: int = 3,
    threshold: float = 5.0,
    influence: float = 3.0,
    lang: Lang | None = None,
) -> LevelShiftsData:
    """Find the level shifts of each unit and the units that dominate the within variation.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel`` panel).
    variable
        A column; when omitted, the first numeric variable that changes over time.
    window
        Periods before and after a date that are compared (default 3).
    threshold
        Absolute score above which a unit is flagged (default 5).
    influence
        A unit is influential when its share of the within variation is at least this many times
        the average share (default 3).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    LevelShiftsData
        The two views.

    Raises
    ------
    VizError
        If ``window`` is not a whole number of at least 2, ``threshold`` or ``influence`` is not a
        positive number, or no unit can be scored.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(window, bool) or not isinstance(window, (int, np.integer)) or window < 2:
        key = "viz.option.ls_window"
        raise VizError(message(key, lang, window=window), key=key)
    for option, value in (("threshold", threshold), ("influence", influence)):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float, np.integer, np.floating))
            or not np.isfinite(value)
            or value <= 0
        ):
            key = "viz.option.ls_number"
            raise VizError(message(key, lang, option=option, value=value), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    name = found.names("variable")[0]
    result = panel.level_shifts(  # type: ignore[attr-defined]
        name, window=int(window), threshold=float(threshold), influence=float(influence)
    )
    table = result.by_unit
    scored = table[table["within_share"].notna()]
    if scored.empty:
        key = "viz.option.ls_none"
        raise VizError(message(key, lang, name=name, window=int(window)), key=key)
    by_share = scored.sort_values("within_share", ascending=False, kind="stable").head(MAX_UNITS)
    flagged = scored[scored["flagged"].astype(bool)]
    by_shift = flagged.reindex(
        flagged["shift"].abs().sort_values(ascending=False, kind="stable").index
    )
    by_shift = by_shift.head(MAX_UNITS)
    return LevelShiftsData(
        variable=name,
        automatic=found.automatic,
        window=int(window),
        threshold=float(threshold),
        influence=float(influence),
        share_labels=by_share.index.to_numpy(),
        share=by_share["within_share"].to_numpy(dtype=float),
        influential=by_share["influential"].to_numpy(dtype=bool),
        shift_labels=by_shift.index.to_numpy(),
        shift=by_shift["shift"].to_numpy(dtype=float),
        shift_period=_positions(panel, by_shift["period"]),
        shift_score=by_shift["max_score"].to_numpy(dtype=float),
        n_scored=int(len(scored)),
        n_flagged=int(len(flagged)),
        n_influential=int(scored["influential"].astype(bool).sum()),
    )
