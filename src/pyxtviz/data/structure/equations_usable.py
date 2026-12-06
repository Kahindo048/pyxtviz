"""``pyxtviz.data.equations_usable``: the equations a dynamic-panel estimator has, by period.

A dynamic estimator (Arellano-Bond, Blundell-Bond) does not use every observation: the
transformation (first differences, or forward orthogonal deviations) and the lags of the
dependent variable need neighbours in the calendar, and a hole costs more than one equation.
``pyxtpanel.PanelData.usable_equations`` counts, for each calendar period, the observations of the
variable, those that give an equation and those that have an instrument.  This computation asks
it for both transformations and keeps the counts of the periods of the window.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["EquationsUsableData", "equations_usable"]

register_messages(
    "viz",
    {
        "viz.option.eq_lags": {
            "en": "lags={lags!r}: give a whole number of lags from 0 to 10.",
            "fr": "lags={lags!r} : donnez un nombre entier de retards de 0 à 10.",
        },
    },
)


@dataclass(frozen=True)
class EquationsUsableData(Result):
    """What ``equations_usable`` draws.

    Attributes
    ----------
    variable
        The dependent variable.
    lags
        Lags of the variable among the regressors.
    positions
        Calendar position of each period of the window.
    observed
        Observations of the variable in each period.
    fd, fod
        Equations usable in each period in first differences and in forward orthogonal deviations.
    fd_instrumented, fod_instrumented
        Equations that also have an instrument.
    n_units
        Units of the panel.
    n_units_fd, n_units_fod
        Units with at least one usable equation, over the whole panel.
    automatic
        Whether the call named no variable and this one was chosen.
    """

    variable: str
    lags: int
    positions: IntArray
    observed: IntArray
    fd: IntArray
    fod: IntArray
    fd_instrumented: IntArray
    fod_instrumented: IntArray
    n_units: int
    n_units_fd: int
    n_units_fod: int
    automatic: bool = False

    def to_frame(self) -> pd.DataFrame:
        """Return the counts of each period.

        Returns
        -------
        pandas.DataFrame
            One row per period (index ``position``): ``observed``, ``fd``, ``fod`` and the
            ``*_instrumented`` counts.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "observed": self.observed,
                "fd": self.fd,
                "fod": self.fod,
                "fd_instrumented": self.fd_instrumented,
                "fod_instrumented": self.fod_instrumented,
            },
            index=pd.Index(self.positions, name="position"),
        )


def equations_usable(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lags: int = 1,
    exog: Sequence[str] = (),
    time: Any = None,
    lang: Lang | None = None,
) -> EquationsUsableData:
    """Count the equations of a dynamic model in each period, in first differences and FOD.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel`` panel: the counts are those of its
        ``usable_equations``).
    variable
        The dependent variable (a column); when omitted, the first numeric variable that changes
        over time.
    lags
        Lags of the variable among the regressors (0 for a static model).
    exog
        Other regressors that must exist after the transformation.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    EquationsUsableData
        The counts of each period.

    Raises
    ------
    VizError
        If ``lags`` is not a whole number from 0 to 10, or the time window holds no period.
    DataError
        If a variable is not in the panel.
    """
    if not isinstance(lags, (int, np.integer)) or isinstance(lags, bool) or not 0 <= lags <= 10:
        key = "viz.option.eq_lags"
        raise VizError(message(key, lang, lags=lags), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    name = found.names("variable")[0]
    window = resolve_time(panel, found.arrays, time, lang=lang)
    results = {
        t: panel.usable_equations(name, lags=int(lags), transform=t, exog=tuple(exog))  # type: ignore[attr-defined]
        for t in ("fd", "fod")
    }
    n_periods = len(results["fd"].by_period)
    positions = np.arange(window.start, min(window.stop, n_periods - 1) + 1, dtype=np.int64)

    def column(t: str, field: str) -> IntArray:
        values = results[t].by_period[field].to_numpy(dtype=np.int64)
        return values[positions]

    return EquationsUsableData(
        variable=name,
        lags=int(lags),
        positions=positions,
        observed=column("fd", "observed"),
        fd=column("fd", "usable"),
        fod=column("fod", "usable"),
        fd_instrumented=column("fd", "instrumented"),
        fod_instrumented=column("fod", "instrumented"),
        n_units=int(results["fd"].n_units),
        n_units_fd=int(results["fd"].n_units_usable),
        n_units_fod=int(results["fod"].n_units_usable),
        automatic=found.automatic,
    )
