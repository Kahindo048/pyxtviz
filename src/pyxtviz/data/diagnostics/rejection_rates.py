"""``pyxtviz.data.rejection_rates``: how often a panel test rejects, on panels shaped like yours.

A test is only as good as its size (how often it rejects when the null is true) and its power (how
often it rejects when it is not).  Both depend on the number of units, the number of periods and
the holes, so this simulates them on the panel's own shape: the same calendar and, for each unit,
the same periods observed (the units are a reproducible sample of ``max_units`` when there are
more).  Each replication draws a new variable, runs the test of ``pyxtpanel`` on it and records
whether the p-value is under ``level``.

Two scenarios, chosen by the test:

* **Unit roots** (``fisher``, ``im_pesaran_shin``, ``levin_lin_chu``, ``breitung``,
  ``harris_tzavalis``, ``cips``): every unit follows ``y_t = rho y_(t-1) + e_t`` with ``e`` normal
  and independent.  The null is a random walk (``rho = 1``); the strength of the alternative is
  ``1 - rho`` (0 is the null).
* **Cross-sectional dependence** (``pesaran_cd``, ``lm_cross_section``, ``friedman``, ``frees``):
  ``y_it = lambda f_t + e_it`` with ``f`` and ``e`` independent standard normals.  The null is
  independence (``lambda = 0``); the strength is ``lambda`` (a correlation of
  ``lambda^2 / (1 + lambda^2)`` between two units).

The same shocks are used for every strength, so that the curves differ by the strength and not by
the luck of the draw.  A test that cannot run on the panel's shape (several need a strongly
balanced panel, or consecutive observations) is kept with the reason ``pyxtpanel`` gives.  The
rates carry a Monte Carlo error of ``sqrt(p (1 - p) / replications)``; with the default 100
replications a size of 5 % is read to within about 4 points, so a size of 8 % is not yet proof of
an oversized test.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import pandas as pd
from pyxtpanel import PyxtpanelError, run_test, xtset
from pyxtpanel.extend import FloatArray, IntArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, require_panel_data, select_units
from pyxtviz.data._results import Result
from pyxtviz.data.diagnostics.test_pvalues import NEEDS_LAGS

__all__ = [
    "DEFAULT_MAX_UNITS",
    "DEFAULT_REPLICATIONS",
    "SCENARIOS",
    "RejectionRatesData",
    "draw_series",
    "rejection_rates",
]

#: The tests each scenario can simulate.
SCENARIOS: Final = {
    "unit_root": (
        "fisher",
        "im_pesaran_shin",
        "levin_lin_chu",
        "breitung",
        "harris_tzavalis",
        "cips",
    ),
    "dependence": ("pesaran_cd", "lm_cross_section", "friedman", "frees"),
}

#: The strengths of the alternative when the call does not give any (the first is the null).
DEFAULT_STRENGTHS: Final = {
    "unit_root": (0.0, 0.05, 0.1, 0.2, 0.3),
    "dependence": (0.0, 0.1, 0.2, 0.35, 0.5),
}

#: Periods simulated before the calendar starts, so that a stationary series is not at its start.
BURN_IN: Final = 20

#: Replications when the call does not say.
DEFAULT_REPLICATIONS: Final = 100

#: Units simulated when the panel has more and the call does not say.
DEFAULT_MAX_UNITS: Final = 40

_SIMULATED: Final = "_simulated"

register_messages(
    "viz",
    {
        "viz.option.rr_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement compris entre 0 et 1, reçu {level!r}.",
        },
        "viz.option.rr_count": {
            "en": "{option} must be a whole number of at least {minimum}, got {got!r}.",
            "fr": "{option} doit être un entier d'au moins {minimum}, reçu {got!r}.",
        },
        "viz.option.rr_tests": {
            "en": "tests must be names among {names}, all of the same kind (unit roots or "
            "dependence), got {got!r}.",
            "fr": "tests doit contenir des noms parmi {names}, tous du même type (racines "
            "unitaires ou dépendance), reçu {got!r}.",
        },
        "viz.option.rr_strengths": {
            "en": "strengths must be at least two increasing numbers starting at 0 (the null)"
            "{bound}, got {got!r}.",
            "fr": "strengths doit contenir au moins deux nombres croissants, le premier valant 0 "
            "(l'hypothèse nulle){bound}, reçu {got!r}.",
        },
        "viz.option.rr_bound": {"en": " and below 1", "fr": " et inférieurs à 1"},
        "viz.option.rr_none": {
            "en": "none of the {n} test(s) can be run on a panel of this shape; the first says: "
            "{reason}",
            "fr": "aucun des {n} test(s) ne peut être lancé sur un panel de cette forme ; le "
            "premier dit : {reason}",
        },
    },
)


@dataclass(frozen=True)
class RejectionRatesData(Result):
    """What ``rejection_rates`` draws.

    Attributes
    ----------
    scenario
        ``"unit_root"`` or ``"dependence"``.
    tests
        The tests asked for, in order.
    ran
        Whether each could be run on a panel of this shape.
    reasons
        Why each one that could not be run could not (empty for the others).
    strengths
        The strengths of the alternative simulated (the first is the null).
    rates
        Rejection rate of each test (rows, ``NaN`` for a test not run) at each strength.
    n_run
        Replications in which each test ran and gave a p-value.
    level
        The level of the decision.
    replications
        Replications asked for.
    n_units, n_units_total, n_periods
        Units simulated, units of the panel, and periods of the calendar.
    """

    scenario: str
    tests: tuple[str, ...]
    ran: np.ndarray
    reasons: tuple[str, ...]
    strengths: FloatArray
    rates: FloatArray
    n_run: IntArray
    level: float
    replications: int
    n_units: int
    n_units_total: int
    n_periods: int

    @property
    def size(self) -> FloatArray:
        """The rejection rate of each test under the null (the first strength)."""
        first: FloatArray = self.rates[:, 0]
        return first

    @property
    def power(self) -> FloatArray:
        """The rejection rate of each test under the strongest alternative."""
        last: FloatArray = self.rates[:, -1]
        return last

    @property
    def band(self) -> float:
        """Half-width of the 95 % interval of a correct size, from the Monte Carlo error."""
        return float(1.96 * np.sqrt(self.level * (1.0 - self.level) / self.replications))

    @property
    def errors(self) -> FloatArray:
        """The Monte Carlo standard error of each rate."""
        with np.errstate(invalid="ignore", divide="ignore"):
            se: FloatArray = np.sqrt(self.rates * (1.0 - self.rates) / np.maximum(self.n_run, 1))
        return se

    def to_frame(self) -> pd.DataFrame:
        """Return the rate of each test at each strength.

        Returns
        -------
        pandas.DataFrame
            One row per test and strength (index ``test``, ``strength``): ``rate``, ``error``
            (Monte Carlo standard error) and ``runs``; tests that could not run are left out.
        """
        rows = np.flatnonzero(self.ran)
        index = pd.MultiIndex.from_product(
            [[self.tests[i] for i in rows], self.strengths], names=["test", "strength"]
        )
        return pd.DataFrame(
            {
                "rate": self.rates[rows].ravel(),
                "error": self.errors[rows].ravel(),
                "runs": self.n_run[rows].ravel(),
            },
            index=index,
        )


def draw_series(
    scenario: str,
    strength: float,
    shocks: FloatArray,
    factor: FloatArray,
    unit_of_row: IntArray,
    period_of_row: IntArray,
) -> FloatArray:
    """Turn the shocks of a replication into the variable of a panel, for one strength.

    Parameters
    ----------
    scenario
        ``"unit_root"`` or ``"dependence"``.
    strength
        ``1 - rho`` for ``"unit_root"``, ``lambda`` for ``"dependence"``.
    shocks
        Normal shocks of each unit in each simulated period, ``(n_units, burn_in + n_periods)``.
    factor
        The common factor of each simulated period (used by ``"dependence"``).
    unit_of_row, period_of_row
        The unit and the calendar position (from 0) of each row of the panel.

    Returns
    -------
    numpy.ndarray
        The variable of each row.
    """
    burn = shocks.shape[1] - (int(np.max(period_of_row)) + 1 if period_of_row.size else 0)
    if scenario == "dependence":
        full = strength * factor[None, :] + shocks
    else:
        rho = 1.0 - strength
        full = np.empty_like(shocks)
        full[:, 0] = shocks[:, 0]
        for t in range(1, shocks.shape[1]):
            full[:, t] = rho * full[:, t - 1] + shocks[:, t]
    out: FloatArray = full[unit_of_row, burn + period_of_row]
    return out


def _count(option: str, value: object, minimum: int, lang: Lang | None) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
        key = "viz.option.rr_count"
        raise VizError(message(key, lang, option=option, minimum=minimum, got=value), key=key)
    return int(value)


def _scenario_and_grid(
    tests: Sequence[str], strengths: Sequence[float] | None, lang: Lang | None
) -> tuple[str, tuple[str, ...], FloatArray]:
    """Return the scenario, the tests (lower case) and the strengths, or refuse them."""
    asked = tuple(str(t).lower() for t in tests)
    scenario = next((s for s, names in SCENARIOS.items() if asked and asked[0] in names), None)
    if scenario is None or any(t not in SCENARIOS[scenario] for t in asked):
        key = "viz.option.rr_tests"
        every = sorted(name for names in SCENARIOS.values() for name in names)
        raise VizError(message(key, lang, names=", ".join(every), got=list(tests)), key=key)
    grid = np.asarray(
        DEFAULT_STRENGTHS[scenario] if strengths is None else list(strengths), dtype=float
    )
    bad = (
        grid.ndim != 1
        or grid.size < 2
        or not np.all(np.isfinite(grid))
        or grid[0] != 0
        or not np.all(np.diff(grid) > 0)
        or (scenario == "unit_root" and not grid[-1] < 1)
    )
    if bad:
        key = "viz.option.rr_strengths"
        bound = message("viz.option.rr_bound", lang) if scenario == "unit_root" else ""
        raise VizError(
            message(key, lang, bound=bound, got=None if strengths is None else list(strengths)),
            key=key,
        )
    return scenario, asked, grid


def _skeleton(whole: Any, selection: UnitSelection) -> Any:
    """Return a small panel of its own with the units drawn, holes included.

    The periods are the positions in the calendar, whatever the dates of the panel are.
    """
    index = whole.index
    keep = np.isin(index.unit_labels[index.unit], selection.labels)
    skeleton = pd.DataFrame(
        {"unit": index.unit_labels[index.unit[keep]], "period": np.asarray(index.rank)[keep]}
    )
    return xtset(skeleton, "unit", "period")


def _run(test: str, used: Any, values: FloatArray, lags: int) -> float:
    """Run ``test`` on the panel ``used`` with ``values`` as its variable; return the p-value."""
    extra = {"lags": lags} if test in NEEDS_LAGS else {}
    column = np.empty(values.size)
    column[np.asarray(used.index.source_row, dtype=np.int64)] = values  # frame order
    data = used.with_frame(used.frame.assign(**{_SIMULATED: column}))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(run_test(test, data, _SIMULATED, **extra).pvalue)


def _pvalue(test: str, used: Any, values: FloatArray, lags: int) -> float:
    """Return the p-value of ``test`` on the panel, or ``NaN`` when it fails on this draw."""
    try:
        return _run(test, used, values, lags)
    except (PyxtpanelError, TypeError, ValueError, FloatingPointError):
        return float("nan")


def _why_not(test: str, used: Any, values: FloatArray, lags: int) -> str:
    """Return the reason ``pyxtpanel`` gives for refusing ``test`` on this panel, or ``""``."""
    try:
        _run(test, used, values, lags)
    except (PyxtpanelError, TypeError) as error:
        return str(error).split(". ")[0].strip()
    return ""


def rejection_rates(
    panel: object,
    *,
    tests: Sequence[str] = ("pesaran_cd",),
    strengths: Sequence[float] | None = None,
    replications: int = DEFAULT_REPLICATIONS,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sim_seed: int = 0,
    lang: Lang | None = None,
) -> RejectionRatesData:
    """Simulate the size and the power of panel tests on the shape of a panel.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``); only its units and periods are used.
    tests
        Names of the tests, all of one scenario (see :data:`SCENARIOS`); default
        ``("pesaran_cd",)``.
    strengths
        Strengths of the alternative, increasing, the first being 0 (the null); unit roots need
        them below 1.  Default: five values for each scenario.
    replications
        Panels drawn for each strength, at least 10 (default :data:`DEFAULT_REPLICATIONS`).
    level
        Level of the decision of each test, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Simulate this many units, a reproducible sample, when the panel has more (default
        :data:`DEFAULT_MAX_UNITS`).
    sim_seed
        Seed of the simulation and of that sample.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    RejectionRatesData
        The rejection rate of each test at each strength.

    Raises
    ------
    VizError
        If an option is invalid, ``panel`` is not a ``PanelData``, or no test can run.
    """
    if not (
        isinstance(level, (int, float, np.integer, np.floating))
        and not isinstance(level, bool)
        and 0 < level < 1
    ):
        key = "viz.option.rr_level"
        raise VizError(message(key, lang, level=level), key=key)
    reps = _count("replications", replications, 10, lang)
    n_max = _count("max_units", max_units, 3, lang)
    n_lags = _count("lags", lags, 0, lang)
    scenario, asked, grid = _scenario_and_grid(tests, strengths, lang)
    whole = require_panel_data(panel, "rejection_rates", lang)
    first = whole.term_arrays([whole.numeric_names[0]])
    selection = select_units(first, sample=n_max, seed=sim_seed, default_sample=n_max, lang=lang)
    used = _skeleton(whole, selection)
    index = used.index
    unit_of_row = np.asarray(index.unit, dtype=np.int64)
    period = np.asarray(index.rank, dtype=np.int64)  # position in the calendar, from 0
    n_units = len(index.unit_labels)
    n_periods = int(used.calendar.n_steps)
    rng = np.random.default_rng(sim_seed)
    steps = BURN_IN + n_periods
    probe = draw_series(
        scenario,
        0.0,
        rng.standard_normal((n_units, steps)),
        rng.standard_normal(steps),
        unit_of_row,
        period,
    )
    reasons = tuple(_why_not(test, used, probe, n_lags) for test in asked)  # can it run at all
    ran = [not reason for reason in reasons]
    if not any(ran):
        key = "viz.option.rr_none"
        raise VizError(message(key, lang, n=len(asked), reason=reasons[0]), key=key)
    pvalues = np.full((reps, grid.size, len(asked)), np.nan)
    for r in range(reps):
        shocks = rng.standard_normal((n_units, steps))
        factor = rng.standard_normal(steps)
        for j, strength in enumerate(grid):
            values = draw_series(scenario, float(strength), shocks, factor, unit_of_row, period)
            for i, test in enumerate(asked):
                if ran[i]:
                    pvalues[r, j, i] = _pvalue(test, used, values, n_lags)
    done = np.isfinite(pvalues)
    n_run = done.sum(axis=0).T.astype(np.int64)  # (tests, strengths)
    rejected = ((pvalues < level) & done).sum(axis=0).T
    with np.errstate(invalid="ignore", divide="ignore"):
        rates = np.where(n_run > 0, rejected / np.maximum(n_run, 1), np.nan)
    if not np.isfinite(rates).any():
        key = "viz.option.rr_none"
        raise VizError(message(key, lang, n=len(asked), reason="no p-value"), key=key)
    return RejectionRatesData(
        scenario=scenario,
        tests=asked,
        ran=np.array(ran, dtype=bool),
        reasons=reasons,
        strengths=grid,
        rates=rates.astype(np.float64),
        n_run=n_run,
        level=float(level),
        replications=reps,
        n_units=n_units,
        n_units_total=int(first.n_units),
        n_periods=n_periods,
    )
