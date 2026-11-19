"""``pyxtviz.data.seasonality``: the sub-series of a variable by month, quarter or cycle phase.

The periods of the calendar are cut in *cycles* of ``season`` periods (a year of 12 months or of 4
quarters; or any cycle, such as an electoral term).  Each period has a *phase* (its month or quarter
for a monthly or quarterly calendar, its position in the cycle otherwise) and a *cycle* (its year,
or its rank).  The values are first taken as deviations from the mean of their unit
(``within=True``, the default), so that the average level of the units does not hide the cycle; for
each phase and each cycle the mean of the units is computed.  A flat sub-series at the same height
in every phase is no seasonality; phases at different heights are a seasonal pattern; a sub-series
that drifts across cycles is a pattern that changes.  ``season`` is inferred for a monthly (12) and
a quarterly (4) calendar and must be given otherwise.
"""

from __future__ import annotations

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
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_SEASON", "SeasonalityData", "seasonality"]

#: Longest cycle drawn (one panel per phase).
MAX_SEASON: Final = 12

register_messages(
    "viz",
    {
        "viz.option.seas_season": {
            "en": "season={season!r}: give a whole number of periods from 2 to {limit}.",
            "fr": "season={season!r} : donnez un nombre entier de périodes de 2 à {limit}.",
        },
        "viz.option.seas_unknown": {
            "en": "the calendar of the panel is not monthly or quarterly: give season=, the number "
            "of periods in a cycle (from 2 to {limit}).",
            "fr": "le calendrier du panel n'est ni mensuel ni trimestriel : donnez season=, le "
            "nombre de périodes d'un cycle (de 2 à {limit}).",
        },
        "viz.option.seas_short": {
            "en": "the window holds {n} period(s), fewer than one cycle of {season}: there is no "
            "seasonality to draw.",
            "fr": "la fenêtre contient {n} période(s), moins qu'un cycle de {season} : il n'y a "
            "pas de saisonnalité à dessiner.",
        },
        "viz.label.seas_months": {
            "en": "Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec",
            "fr": "janv.,févr.,mars,avr.,mai,juin,juil.,août,sept.,oct.,nov.,déc.",
        },
        "viz.label.seas_phase": {"en": "{kind} {n}", "fr": "{kind} {n}"},
        "viz.label.seas_phase_kind": {"en": "phase", "fr": "phase"},
    },
)


@dataclass(frozen=True)
class SeasonalityData(Result):
    """What ``seasonality`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    season
        Periods in a cycle.
    phase_names
        Name of each phase (month names, ``Q1``..., or ``phase 1``...).
    cycles
        Label of each cycle (the year for a monthly or quarterly calendar, else its rank).
    mean
        ``(season, n_cycles)`` mean over the units of the variable in each phase and cycle (``NaN``
        where there is no row).
    phase_mean
        Mean of each phase over all its rows.
    n_obs
        Rows of each phase.
    within
        Whether the values are deviations from the unit mean.
    """

    variable: str
    automatic: bool
    season: int
    phase_names: tuple[str, ...]
    cycles: IntArray
    mean: FloatArray
    phase_mean: FloatArray
    n_obs: IntArray
    within: bool

    @property
    def amplitude(self) -> float:
        """Distance between the highest and the lowest phase mean."""
        return float(np.nanmax(self.phase_mean) - np.nanmin(self.phase_mean))

    def to_frame(self) -> pd.DataFrame:
        """Return the mean of each phase in each cycle.

        Returns
        -------
        pandas.DataFrame
            One row per phase (index ``phase``), one column per cycle.
        """
        import pandas as pd

        return pd.DataFrame(
            self.mean,
            index=pd.Index(list(self.phase_names), name="phase"),
            columns=pd.Index(self.cycles, name="cycle"),
        )


def seasonality(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    season: int | None = None,
    within: bool = True,
    time: Any = None,
    lang: Lang | None = None,
) -> SeasonalityData:
    """Compute the mean of a variable in each phase of a cycle, cycle by cycle.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    season
        Periods in a cycle, from 2 to 12; inferred for a monthly (12) or quarterly (4) calendar.
    within
        Take the deviations from the unit mean first (default ``True``).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors and of the month names.

    Returns
    -------
    SeasonalityData
        The sub-series of each phase.

    Raises
    ------
    VizError
        If ``season`` is not a whole number from 2 to 12, cannot be inferred, or the window holds
        fewer periods than a cycle.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if season is not None and (
        isinstance(season, bool)
        or not isinstance(season, (int, np.integer))
        or not 2 <= season <= MAX_SEASON
    ):
        key = "viz.option.seas_season"
        raise VizError(message(key, lang, season=season, limit=MAX_SEASON), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    calendar = panel.calendar
    freq = str(calendar.freq) if calendar.freq is not None else ""
    positions = np.arange(window.start, window.stop + 1, dtype=np.int64)
    dated = freq in ("M", "Q") and season is None
    if season is None and not dated:
        key = "viz.option.seas_unknown"
        raise VizError(message(key, lang, limit=MAX_SEASON), key=key)
    if dated:
        stamps = calendar.datetimes(positions)
        season = 12 if freq == "M" else 4
        phase_of = np.asarray(stamps.month if freq == "M" else stamps.quarter) - 1
        cycle_of = np.asarray(stamps.year)
        phase_by_position = dict(zip(positions.tolist(), phase_of.tolist(), strict=True))
        cycle_by_position = dict(zip(positions.tolist(), cycle_of.tolist(), strict=True))
        names = (
            tuple(message("viz.label.seas_months", lang).split(","))
            if freq == "M"
            else tuple(f"Q{i}" for i in range(1, 5))
        )
    else:
        assert season is not None
        phase_by_position = {p: p % season for p in positions.tolist()}
        cycle_by_position = {p: p // season for p in positions.tolist()}
        kind = message("viz.label.seas_phase_kind", lang)
        names = tuple(
            message("viz.label.seas_phase", lang, kind=kind, n=i + 1) for i in range(season)
        )
    if positions.size < season:
        key = "viz.option.seas_short"
        raise VizError(message(key, lang, n=int(positions.size), season=season), key=key)
    x = np.where(window.mask, arrays.values[:, 0], np.nan)
    if within:
        seen = np.isfinite(x)
        count = np.bincount(arrays.unit_of_row[seen], minlength=arrays.n_units)
        mean = np.bincount(arrays.unit_of_row[seen], weights=x[seen], minlength=arrays.n_units)
        x = x - (mean / np.maximum(count, 1))[arrays.unit_of_row]
    keep = window.mask & np.isfinite(x)
    row_phase = np.array(
        [phase_by_position[p] for p in arrays.time_index[keep].tolist()], dtype=np.int64
    )
    row_cycle = np.array(
        [cycle_by_position[p] for p in arrays.time_index[keep].tolist()], dtype=np.int64
    )
    cycles, cycle_code = np.unique(row_cycle, return_inverse=True)
    values = x[keep]
    total = np.zeros((season, cycles.size))
    seen_cells = np.zeros((season, cycles.size))
    np.add.at(total, (row_phase, cycle_code), values)
    np.add.at(seen_cells, (row_phase, cycle_code), 1.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        cell = np.where(seen_cells > 0, total / seen_cells, np.nan)
    n_obs = np.bincount(row_phase, minlength=season)
    phase_mean = np.where(
        n_obs > 0,
        np.bincount(row_phase, weights=values, minlength=season) / np.maximum(n_obs, 1),
        np.nan,
    )
    return SeasonalityData(
        variable=name,
        automatic=found.automatic,
        season=int(season),
        phase_names=names,
        cycles=cycles.astype(np.int64),
        mean=cell,
        phase_mean=phase_mean,
        n_obs=n_obs.astype(np.int64),
        within=bool(within),
    )
