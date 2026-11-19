"""``pyxtviz.data.test_pvalues``: what several panel tests say about one variable, side by side.

Each test is run with ``run_test(name, panel, variable)`` of ``pyxtpanel`` and keeps its statistic,
its p-value and its null hypothesis in the language asked.  By default the unit-root tests that
take one variable (the Fisher-type, Im-Pesaran-Shin, Levin-Lin-Chu, Breitung, Harris-Tzavalis,
Hadri and CIPS tests) and the tests of cross-sectional dependence (Pesaran CD, Breusch-Pagan LM,
Friedman and Frees); ``tests`` names others, any test of ``list_tests()`` whose ``inputs`` is
``"panel"``.  A test that cannot run on the panel (several need a strongly balanced panel) is kept
with the reason ``pyxtpanel`` gives, instead of being dropped, so that the dashboard shows what
could not be said.  The nulls differ: rejecting the null of a unit-root test means stationarity,
that of the Hadri test means a unit root, that of a dependence test means dependence; the figure
writes each null beside its test.

The tests are run on the whole panel, or on a reproducible sample of ``max_units`` units when there
are more (a unit-root test runs a regression per unit); the figure says so.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
from pyxtpanel import PyxtpanelError, list_tests, run_test
from pyxtpanel.extend import FloatArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, require_panel_data, resolve_variables, select_units
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "DEFAULT_MAX_UNITS",
    "DEFAULT_TESTS",
    "NEEDS_LAGS",
    "TestPvaluesData",
    "test_pvalues",
]

#: The tests run when the call does not choose: unit roots, then cross-sectional dependence.
DEFAULT_TESTS: Final = (
    "fisher",
    "im_pesaran_shin",
    "levin_lin_chu",
    "breitung",
    "harris_tzavalis",
    "hadri",
    "cips",
    "pesaran_cd",
    "lm_cross_section",
    "friedman",
    "frees",
)

#: The tests that ask for a number of lags (checked on ``pyxtpanel``: they refuse a call without).
NEEDS_LAGS: Final = frozenset({"fisher", "cips"})

#: Units the tests are run on when the panel has more and the call does not say.
DEFAULT_MAX_UNITS: Final = 200

register_messages(
    "viz",
    {
        "viz.option.tp_level": {
            "en": "level must be a number strictly between 0 and 1, got {level!r}.",
            "fr": "level doit être un nombre strictement compris entre 0 et 1, reçu {level!r}.",
        },
        "viz.option.tp_tests": {
            "en": "tests must be names of tests that take a panel and a variable ({names}), got "
            "{got!r}.",
            "fr": "tests doit contenir des noms de tests qui prennent un panel et une variable "
            "({names}), reçu {got!r}.",
        },
        "viz.option.tp_none": {
            "en": "none of the {n} tests could be run on {name!r}; the first says: {reason}",
            "fr": "aucun des {n} tests n'a pu être lancé sur « {name} » ; le premier dit : "
            "{reason}",
        },
        "viz.option.tp_max_units": {
            "en": "max_units must be a whole number of at least 3, got {max_units!r}.",
            "fr": "max_units doit être un entier d'au moins 3, reçu {max_units!r}.",
        },
    },
)


@dataclass(frozen=True)
class TestPvaluesData(Result):
    """What ``test_pvalues`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    level
        The level of the decision (a p-value below it rejects the null).
    lags
        Lags given to the tests that ask for them.
    selection
        The units the tests were run on and how they were chosen.
    names, titles, nulls
        For each test, in the order asked: its name, its title and its null hypothesis, in the
        language of the call.
    ran
        Whether the test ran and gave a p-value.
    statistic, pvalue
        Statistic and p-value of each test (``NaN`` when it did not run).
    statistic_names
        How each statistic is called (``"z"``, ``"chi2"``; empty when it did not run).
    reasons
        Why a test did not run (empty when it did).
    """

    # Not a pytest test class despite the name.
    __test__ = False

    variable: str
    automatic: bool
    level: float
    lags: int
    selection: UnitSelection
    names: tuple[str, ...]
    titles: tuple[str, ...]
    nulls: tuple[str, ...]
    ran: np.ndarray
    statistic: FloatArray
    pvalue: FloatArray
    statistic_names: tuple[str, ...]
    reasons: tuple[str, ...]

    @property
    def rejects(self) -> np.ndarray:
        """Whether each test rejects its null at ``level`` (``False`` if it did not run)."""
        with np.errstate(invalid="ignore"):
            rejected: np.ndarray = self.ran & (self.pvalue < self.level)
        return rejected

    @property
    def n_run(self) -> int:
        """Tests that ran."""
        return int(self.ran.sum())

    @property
    def n_reject(self) -> int:
        """Tests that reject their null."""
        return int(self.rejects.sum())

    def to_frame(self) -> pd.DataFrame:
        """Return the tests as a table.

        Returns
        -------
        pandas.DataFrame
            One row per test (index ``test``): ``statistic``, ``pvalue``, ``rejects``, ``null`` and
            ``reason``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "statistic": self.statistic,
                "pvalue": self.pvalue,
                "rejects": self.rejects,
                "null": self.nulls,
                "reason": self.reasons,
            },
            index=pd.Index(self.names, name="test"),
        )


def _first_sentence(text: str) -> str:
    """Return the first sentence of an error message (up to the first full stop and space)."""
    head = text.strip().split(". ")[0].strip()
    return head if head.endswith(".") else head + "."


def test_pvalues(
    panel: object,
    variable: str | None = None,
    *,
    tests: Sequence[str] | None = None,
    level: float = 0.05,
    lags: int = 1,
    max_units: int = DEFAULT_MAX_UNITS,
    sample_seed: int = 0,
    lang: Lang | None = None,
) -> TestPvaluesData:
    """Run several panel tests on one variable and keep their p-values.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A numeric column; when omitted, the first numeric variable that changes over time.
    tests
        Names of the tests to run (default: :data:`DEFAULT_TESTS`); any test of ``list_tests()``
        whose ``inputs`` is ``"panel"``.
    level
        Level of the decision of each test, strictly between 0 and 1 (default 0.05).
    lags
        Lags given to the tests that ask for them (default 1).
    max_units
        Run the tests on a reproducible sample of this many units when the panel has more
        (default :data:`DEFAULT_MAX_UNITS`).
    sample_seed
        Seed of that sample.
    lang
        ``"en"`` or ``"fr"``: language of the errors and of the hypotheses.

    Returns
    -------
    TestPvaluesData
        The statistic, the p-value and the null hypothesis of each test.

    Raises
    ------
    VizError
        If ``level``, ``tests`` or ``max_units`` is invalid, ``panel`` is not a ``PanelData``, or no
        test could be run.
    DataError
        If the column is not in the panel or is not numeric.
    """
    if not (
        isinstance(level, (int, float, np.integer, np.floating))
        and not isinstance(level, bool)
        and 0 < level < 1
    ):
        key = "viz.option.tp_level"
        raise VizError(message(key, lang, level=level), key=key)
    if not (
        isinstance(max_units, (int, np.integer))
        and not isinstance(max_units, bool)
        and max_units >= 3
    ):
        key = "viz.option.tp_max_units"
        raise VizError(message(key, lang, max_units=max_units), key=key)
    table = list_tests()
    available = sorted(table.index[table["inputs"] == "panel"].tolist())
    asked = tuple(DEFAULT_TESTS if tests is None else (str(t).lower() for t in tests))
    if not asked or any(t not in available for t in asked):
        key = "viz.option.tp_tests"
        raise VizError(
            message(
                key, lang, names=", ".join(available), got=None if tests is None else list(tests)
            ),
            key=key,
        )
    whole = require_panel_data(panel, "test_pvalues", lang)
    found = resolve_variables(whole, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    selection = select_units(
        arrays, sample=max_units, seed=sample_seed, default_sample=max_units, lang=lang
    )
    used = whole.select(units=selection.labels.tolist()) if selection.is_partial else whole
    titles, nulls, stats_, pvalues, symbols, reasons, ran = [], [], [], [], [], [], []
    for test in asked:
        extra = {"lags": int(lags)} if test in NEEDS_LAGS else {}
        outcome = None
        reason = ""
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                outcome = run_test(test, used, name, **extra)
        except (PyxtpanelError, TypeError) as error:
            reason = _first_sentence(str(error))
        if outcome is not None and not np.isfinite(outcome.pvalue):
            reason = "the test gives no p-value on this panel."
        done = outcome is not None and not reason
        titles.append(outcome.title(lang) if outcome is not None else test)
        nulls.append(outcome.null(lang) if outcome is not None else "")
        stats_.append(outcome.statistic if outcome is not None and done else np.nan)
        pvalues.append(outcome.pvalue if outcome is not None and done else np.nan)
        symbols.append(outcome.statistic_name if outcome is not None and done else "")
        reasons.append(reason)
        ran.append(done)
    if not any(ran):
        key = "viz.option.tp_none"
        raise VizError(message(key, lang, n=len(asked), name=name, reason=reasons[0]), key=key)
    return TestPvaluesData(
        variable=name,
        automatic=found.automatic,
        level=float(level),
        lags=int(lags),
        selection=selection,
        names=asked,
        titles=tuple(titles),
        nulls=tuple(nulls),
        ran=np.array(ran, dtype=bool),
        statistic=np.array(stats_, dtype=float),
        pvalue=np.array(pvalues, dtype=float),
        statistic_names=tuple(symbols),
        reasons=tuple(reasons),
    )
