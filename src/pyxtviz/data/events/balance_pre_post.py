"""``pyxtviz.data.balance_pre_post``: covariates of treated units and controls, compared.

The same comparison as ``pretrend_check`` (see :mod:`pyxtviz.data.pretrend_check`): for each cohort
(the units whose event falls in the same period) the treated units are compared with the *controls*
of the cohort, the units not yet treated on the same dates (their event is later, or they are never
treated).  For each covariate and each unit, the mean over ``window`` periods before the event
(steps ``-window`` to ``-1``) and over ``window`` periods from the event (steps ``0`` to
``window - 1``); the (unit, cohort) pairs are pooled.  The *standardised mean difference* of a
covariate is

    (mean of the treated - mean of the controls) / sqrt((variance treated + variance controls) / 2)

with the means and the sample variances taken over the pooled pairs, so that covariates in
different units share one scale.  It is a descriptive measure, not a test.  A cohort with no
treated unit observed or no control is left out (``n_skipped``).  A control unit may serve several
cohorts.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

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
from pyxtviz.data._events import NEVER, find_events
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_THRESHOLD", "DEFAULT_WINDOW", "BalancePrePostData", "balance_pre_post"]

#: Periods before and after the event over which each unit is averaged.
DEFAULT_WINDOW = 3

#: The usual reading of a well balanced covariate: an absolute standardised difference below it.
DEFAULT_THRESHOLD = 0.1

register_messages(
    "viz",
    {
        "viz.option.bpp_window": {
            "en": "window must be a whole number of periods, at least 1, got {window!r}.",
            "fr": "window doit être un nombre entier de périodes, au moins 1, reçu {window!r}.",
        },
        "viz.option.bpp_threshold": {
            "en": "threshold must be a positive number, got {threshold!r}.",
            "fr": "threshold doit être un nombre positif, reçu {threshold!r}.",
        },
        "viz.option.bpp_empty": {
            "en": "no cohort has both treated units and controls (not yet or never treated) "
            "observed on the same dates within {window} periods of the event, so there is "
            "nothing to compare.",
            "fr": "aucune cohorte n'a à la fois des unités traitées et des témoins (pas encore ou "
            "jamais traitées) observés aux mêmes dates à moins de {window} périodes de "
            "l'événement, il n'y a rien à comparer.",
        },
    },
)

#: Phases, in the order of the arrays.
PHASES = ("pre", "post")


@dataclass(frozen=True)
class BalancePrePostData(Result):
    """What ``balance_pre_post`` draws.

    Attributes
    ----------
    names
        The covariates, in the order drawn (the largest absolute difference before the event
        first).
    automatic
        Whether the call named no variables and these were chosen.
    event
        The indicator or the event period column that defined the events.
    window
        Periods before and after the event over which each unit is averaged.
    threshold
        The absolute difference under which a covariate is read as balanced.
    smd
        ``(2, n_variables)`` standardised mean difference before (row 0) and after (row 1) the
        event; ``NaN`` where undefined (fewer than two pairs, or no spread in either group).
    mean, sd, count
        ``(2, 2, n_variables)``: by phase (before, after), by group (treated, controls): the mean
        and the standard deviation of the unit means, and how many (unit, cohort) pairs.
    n_cohorts, n_skipped
        Cohorts compared, and cohorts left out for want of treated units or controls.
    n_treated, n_control
        Distinct treated units and distinct control units that contribute.
    """

    names: tuple[str, ...]
    automatic: bool
    event: str
    window: int
    threshold: float
    smd: FloatArray
    mean: FloatArray
    sd: FloatArray
    count: IntArray
    n_cohorts: int
    n_skipped: int
    n_treated: int
    n_control: int

    @property
    def n_balanced_before(self) -> int:
        """Covariates whose absolute difference before the event is below the threshold."""
        return int((np.abs(self.smd[0]) < self.threshold).sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the differences by covariate.

        Returns
        -------
        pandas.DataFrame
            One row per covariate (index ``variable``): ``smd_pre``, ``smd_post`` and the means
            of the two groups in the two phases.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "smd_pre": self.smd[0],
                "smd_post": self.smd[1],
                "mean_treated_pre": self.mean[0, 0],
                "mean_control_pre": self.mean[0, 1],
                "mean_treated_post": self.mean[1, 0],
                "mean_control_post": self.mean[1, 1],
            },
            index=pd.Index(self.names, name="variable"),
        )


def balance_pre_post(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    indicator: str | None = None,
    event_period: str | None = None,
    window: int = DEFAULT_WINDOW,
    threshold: float = DEFAULT_THRESHOLD,
    lang: Lang | None = None,
) -> BalancePrePostData:
    """Compute the standardised difference of covariates between treated units and controls.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        Numeric columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (the figure says so).
    indicator
        Name of a 0/1 column; the event of a unit is the first period in which it is non-zero.
    event_period
        Name of a column holding the period of the event (constant within the unit, missing if
        never treated).  Exactly one of ``indicator`` and ``event_period`` is given.
    window
        Periods before the event, and from it, over which each unit is averaged (default 3).
    threshold
        Absolute difference under which a covariate is read as balanced (default 0.1).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    BalancePrePostData
        The differences, before and after the event.

    Raises
    ------
    VizError
        If ``window`` or ``threshold`` is invalid, the event is not defined, or no cohort has both
        treated units and controls.
    DataError
        If a column is not in the panel or is not numeric.
    """
    if not (isinstance(window, (int, np.integer)) and not isinstance(window, bool) and window >= 1):
        key = "viz.option.bpp_window"
        raise VizError(message(key, lang, window=window), key=key)
    if not (
        isinstance(threshold, (int, float, np.integer, np.floating))
        and not isinstance(threshold, bool)
        and threshold > 0
    ):
        key = "viz.option.bpp_threshold"
        raise VizError(message(key, lang, threshold=threshold), key=key)
    found = resolve_variables(panel, variables=variables, auto="variables", lang=lang)
    arrays = found.arrays
    names = found.names("variables")
    values = found.values("variables")
    k = len(names)
    events = find_events(panel, arrays, indicator=indicator, event_period=event_period, lang=lang)
    unit_of_row, position, n_units = arrays.unit_of_row, arrays.time_index, arrays.n_units
    ahead = np.where(
        events.event[unit_of_row] == NEVER, np.iinfo(np.int64).max, events.event[unit_of_row]
    )
    finite = np.isfinite(values)
    # sufficient statistics over the pooled (unit, cohort) pairs: [phase, group, variable]
    n_pairs = np.zeros((2, 2, k), dtype=np.int64)
    total = np.zeros((2, 2, k))
    squares = np.zeros((2, 2, k))
    used = np.zeros((2, n_units), dtype=bool)
    n_cohorts = n_skipped = 0
    for e in np.unique(events.event[events.treated]):
        step = position - int(e)
        near = (step >= -window) & (step < window)
        phase_rows = (near & (step < 0), near & (step >= 0))
        groups = (ahead == e, ahead > e)
        pairs = np.zeros((2, 2, k), dtype=np.int64)
        sums = np.zeros((2, 2, k))
        sqs = np.zeros((2, 2, k))
        members = np.zeros((2, n_units), dtype=bool)
        for p, in_phase in enumerate(phase_rows):
            for g, group in enumerate(groups):
                rows = in_phase & group
                for j in range(k):
                    r = rows & finite[:, j]
                    count = np.bincount(unit_of_row[r], minlength=n_units)
                    mean = np.bincount(unit_of_row[r], weights=values[r, j], minlength=n_units)
                    has = count > 0
                    unit_mean = mean[has] / count[has]
                    pairs[p, g, j] = int(has.sum())
                    sums[p, g, j] = unit_mean.sum()
                    sqs[p, g, j] = (unit_mean**2).sum()
                    members[g] |= has
        if not members[0].any() or not members[1].any():
            n_skipped += 1
            continue
        n_cohorts += 1
        n_pairs += pairs
        total += sums
        squares += sqs
        used |= members
    if n_cohorts == 0:
        key = "viz.option.bpp_empty"
        raise VizError(message(key, lang, window=window), key=key)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(n_pairs > 0, total / np.maximum(n_pairs, 1), np.nan)
        variance = np.where(
            n_pairs > 1,
            (squares - n_pairs * mean**2) / np.maximum(n_pairs - 1, 1),
            np.nan,
        )
        variance = np.maximum(variance, 0.0)
        spread = np.sqrt((variance[:, 0] + variance[:, 1]) / 2)
        smd = np.where(spread > 0, (mean[:, 0] - mean[:, 1]) / spread, np.nan)
    order = np.argsort(-np.nan_to_num(np.abs(smd[0]), nan=-1.0), kind="stable")
    return BalancePrePostData(
        names=tuple(names[i] for i in order),
        automatic=found.automatic,
        event=events.name,
        window=int(window),
        threshold=float(threshold),
        smd=smd[:, order],
        mean=mean[:, :, order],
        sd=np.sqrt(variance)[:, :, order],
        count=n_pairs[:, :, order],
        n_cohorts=n_cohorts,
        n_skipped=n_skipped,
        n_treated=int(used[0].sum()),
        n_control=int(used[1].sum()),
    )
