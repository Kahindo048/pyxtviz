"""``pyxtviz.data.residual_by_unit``: the variance of the residuals, unit by unit.

The residuals are a column of the panel (see :mod:`pyxtviz.data.residual_qq`).  By default each
residual is *within*: the mean of its unit is removed, as in the residuals of a fixed-effects fit,
which is what the test below expects; with ``within=False`` the column is used as it is.  The
units with fewer than two residuals are left out.

The test is the modified Wald test for groupwise heteroskedasticity of ``pyxtpanel``
(``run_test("wald_groupwise", residuals, offsets)``, validated there against Stata's ``xttest3``),
run on **all** the units kept, not only the ones drawn.  Its null hypothesis is the same error
variance in every unit; the statistic is chi-square with one degree of freedom per unit.  It
**needs long panels**: ``pyxtpanel`` reports that with 40 units and normal errors the nominal 5 %
test rejects always at ``T = 8``, about 37 % of the time at ``T = 50`` and about 10 % at
``T = 200``; ``SHORT_T`` is the number of periods under which the figure says so.

For each unit drawn: the standard deviation of its residuals (the root of the mean of their
squares) and its contribution to the statistic.  The overall standard deviation is the one the
test compares the units with.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel import NumericalError, run_test
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, resolve_variables, select_units
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "DEFAULT_SAMPLE",
    "MIN_RESIDUALS",
    "SHORT_T",
    "SORTS",
    "ResidualByUnitData",
    "residual_by_unit",
]

#: Units drawn when more are tested and the call does not say.
DEFAULT_SAMPLE: Final = 60

#: Residuals a unit needs to be kept.
MIN_RESIDUALS: Final = 2

#: Under this median number of periods per unit the figure warns that the test over-rejects.
SHORT_T: Final = 50

#: The orders of the units.
SORTS: Final = ("sd", "unit")

register_messages(
    "viz",
    {
        "viz.option.rbu_sort": {
            "en": "sort must be 'sd' or 'unit', got {sort!r}.",
            "fr": "sort doit valoir 'sd' ou 'unit', reçu {sort!r}.",
        },
        "viz.option.rbu_few": {
            "en": "{name!r} has residuals for {n} units with at least {m} each; the test of equal "
            "variances needs at least 2 such units.",
            "fr": "« {name} » a des résidus pour {n} unités en ayant au moins {m} chacune ; le "
            "test d'égalité des variances en exige au moins 2.",
        },
        "viz.option.rbu_undefined": {
            "en": "the test of equal variances is not defined for {name!r}: no unit has a usable "
            "variance of its squared residuals (every unit has constant squared residuals).",
            "fr": "le test d'égalité des variances n'est pas défini pour « {name} » : aucune unité "
            "n'a de variance utilisable de ses résidus au carré (résidus au carré constants).",
        },
    },
)


@dataclass(frozen=True)
class ResidualByUnitData(Result):
    """What ``residual_by_unit`` draws.

    Attributes
    ----------
    variable
        Name of the column of residuals.
    automatic
        Whether the call named no variable and this one was chosen.
    within
        Whether the mean of each unit was removed before the test.
    selection
        The units drawn and how they were chosen.
    labels
        Identifier of each unit drawn, in the order drawn.
    sd
        Standard deviation of the residuals of each unit drawn (root of the mean of their
        squares).
    n_obs
        Residuals of each unit drawn.
    contribution
        Term of each unit drawn in the Wald statistic (``NaN`` for a unit with no usable variance
        of its squared residuals, which adds nothing).
    overall_sd
        Standard deviation of all the residuals, the value the test compares the units with.
    statistic, pvalue, df
        The Wald statistic over all the units kept, its p-value and its degrees of freedom.
    n_tested
        Units in the test (those with at least ``MIN_RESIDUALS`` residuals).
    n_left_out
        Units with fewer residuals, left out.
    n_skipped
        Units in the test whose squared residuals are constant: they add nothing to the
        statistic though they count in its degrees of freedom.
    median_t
        Median number of residuals per unit tested.
    highlight
        Row (in the order drawn) of each unit named in ``highlight`` that is drawn.
    """

    variable: str
    automatic: bool
    within: bool
    selection: UnitSelection
    labels: np.ndarray
    sd: FloatArray
    n_obs: IntArray
    contribution: FloatArray
    overall_sd: float
    statistic: float
    pvalue: float
    df: int
    n_tested: int
    n_left_out: int
    n_skipped: int
    median_t: float
    highlight: IntArray

    @property
    def is_short(self) -> bool:
        """Whether the units have so few periods that the test over-rejects."""
        return self.median_t < SHORT_T

    @property
    def n_units(self) -> int:
        """Units drawn."""
        return int(self.labels.size)

    def to_frame(self) -> pd.DataFrame:
        """Return the units drawn.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``sd``, ``n_obs`` and ``contribution``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"sd": self.sd, "n_obs": self.n_obs, "contribution": self.contribution},
            index=pd.Index(self.labels, name="unit"),
        )


def residual_by_unit(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    within: bool = True,
    sort: str = "sd",
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    lang: Lang | None = None,
) -> ResidualByUnitData:
    """Test whether the variance of the residuals is the same in every unit.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The column of residuals; when omitted, the first numeric variable that changes over time.
    within
        Remove the mean of each unit from its residuals (default), as in the residuals of a
        fixed-effects fit.
    sort
        ``"sd"`` (default: the largest standard deviation first) or ``"unit"`` (the order of the
        panel).
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default every unit
        tested, or a reproducible sample of :data:`DEFAULT_SAMPLE`.  The test always uses every
        unit.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    ResidualByUnitData
        The spread of the residuals of the units drawn and the test over all the units.

    Raises
    ------
    VizError
        If ``sort`` is invalid, fewer than two units have residuals, the test is not defined, or
        an option of the units is invalid.
    DataError
        If the column is not in the panel or is not numeric.
    """
    if sort not in SORTS:
        key = "viz.option.rbu_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    e = arrays.values[:, 0].copy()
    unit_of_row, n_units = arrays.unit_of_row, arrays.n_units
    valid = np.isfinite(e)
    count = np.bincount(unit_of_row[valid], minlength=n_units)
    total = np.bincount(unit_of_row[valid], weights=e[valid], minlength=n_units)
    with np.errstate(invalid="ignore", divide="ignore"):
        centre = np.where(count > 0, total / np.maximum(count, 1), 0.0)
    if within:
        e = e - centre[unit_of_row]
    kept_unit = count >= MIN_RESIDUALS
    if int(kept_unit.sum()) < 2:
        key = "viz.option.rbu_few"
        raise VizError(
            message(key, lang, name=name, n=int(kept_unit.sum()), m=MIN_RESIDUALS), key=key
        )
    use = valid & kept_unit[unit_of_row]
    tested_codes = np.flatnonzero(kept_unit)
    offsets = np.concatenate([[0], np.cumsum(count[tested_codes])]).astype(np.int64)
    try:
        test = run_test("wald_groupwise", e[use], offsets)
    except NumericalError:
        key = "viz.option.rbu_undefined"
        raise VizError(message(key, lang, name=name), key=key) from None
    table = test.details
    assert table is not None
    contribution_all = table["contribution"].to_numpy(dtype=float)
    variance_all = table["variance"].to_numpy(dtype=float)
    n_all = table["T"].to_numpy(dtype=np.int64)
    row_of_code = np.full(n_units, -1, dtype=np.int64)
    row_of_code[tested_codes] = np.arange(tested_codes.size)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=e,
        eligible=kept_unit,
        lang=lang,
    )
    drawn = selection.codes[kept_unit[selection.codes]]
    rows = row_of_code[drawn]
    if sort == "sd":
        ranking = np.argsort(-variance_all[rows], kind="stable")
        rows, drawn = rows[ranking], drawn[ranking]
    overall = float(np.mean((e[use] - e[use].mean()) ** 2))
    place = {int(code): i for i, code in enumerate(drawn.tolist())}
    marked = np.array(
        [place[int(c)] for c in selection.highlight.tolist() if int(c) in place], dtype=np.int64
    )
    return ResidualByUnitData(
        variable=name,
        automatic=found.automatic,
        within=bool(within),
        selection=selection,
        labels=arrays.unit_labels[drawn],
        sd=np.sqrt(variance_all[rows]),
        n_obs=n_all[rows],
        contribution=contribution_all[rows],
        overall_sd=float(np.sqrt(overall)),
        statistic=float(test.statistic),
        pvalue=float(test.pvalue),
        df=int(test.df[0]),
        n_tested=int(tested_codes.size),
        n_left_out=int(n_units - tested_codes.size),
        n_skipped=int(np.isnan(contribution_all).sum()),
        median_t=float(np.median(n_all)),
        highlight=marked,
    )
