"""``pyxtviz.data.qq_between_within``: are the unit means and the deviations from them normal.

A variable of a panel has two parts: the mean of each unit (between) and what is left once the
mean of the unit is removed (within).  Each part is standardised and its order statistics are set
against the quantiles of the standard normal, as for the residuals (see
:mod:`pyxtviz.data.diagnostics.residual_qq`, whose plotting positions, thinning and
Jarque-Bera test are used here):

* ``between``: one value per unit, its mean over the window (``n_units`` values);
* ``within``: the values minus the mean of their unit (units seen once have no deviation).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, Lang, register_messages

from pyxtviz.data._common import TimeWindow, resolve_time, resolve_variables
from pyxtviz.data._results import Result
from pyxtviz.data.diagnostics.residual_qq import QqPanel, qq_panel

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["QqBetweenWithinData", "qq_between_within"]

register_messages(
    "viz",
    {
        "viz.option.qqbw_few": {
            "en": "the {part} values of {name!r} are {n}: a quantile plot needs at least "
            "{minimum} values that are not missing.",
            "fr": "les valeurs {part} de « {name} » sont au nombre de {n} : un graphique "
            "quantile-quantile demande au moins {minimum} valeurs non manquantes.",
        },
        "viz.option.qqbw_constant": {
            "en": "the {part} values of {name!r} are all equal: nothing to compare with the "
            "normal distribution.",
            "fr": "les valeurs {part} de « {name} » sont toutes égales : rien à comparer à la loi "
            "normale.",
        },
        "viz.option.rqq_part_between": {"en": "between-unit", "fr": "inter-unités"},
    },
)


@dataclass(frozen=True)
class QqBetweenWithinData(Result):
    """What ``qq_between_within`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    between, within
        The two quantile-quantile plots.
    window
        The part of the calendar used.
    """

    variable: str
    automatic: bool
    between: QqPanel
    within: QqPanel
    window: TimeWindow

    @property
    def panels(self) -> tuple[QqPanel, QqPanel]:
        """The two plots, in the order drawn."""
        return self.between, self.within

    def to_frame(self) -> pd.DataFrame:
        """Return the points drawn.

        Returns
        -------
        pandas.DataFrame
            One row per point: ``kind`` (``"between"`` or ``"within"``), ``theoretical`` and
            ``sample``.
        """
        import pandas as pd

        return pd.concat(
            [
                pd.DataFrame({"kind": p.kind, "theoretical": p.theoretical, "sample": p.sample})
                for p in self.panels
            ],
            ignore_index=True,
        )


def qq_between_within(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> QqBetweenWithinData:
    """Compare the unit means and the deviations from them with the normal distribution.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    QqBetweenWithinData
        The two plots and the figures that go with them.

    Raises
    ------
    VizError
        If fewer than 8 unit means (or 8 deviations) are available, or a sample is constant.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    keep = window.mask & np.isfinite(y)
    values = y[keep]
    unit = arrays.unit_of_row[keep]
    count = np.bincount(unit, minlength=arrays.n_units)
    total = np.bincount(unit, weights=values, minlength=arrays.n_units)
    seen = count > 0
    mean = total[seen] / count[seen]
    options = {"few_key": "viz.option.qqbw_few", "constant_key": "viz.option.qqbw_constant"}
    between = qq_panel("between", mean, int(seen.sum()), name, lang, **options)
    several = (count >= 2)[unit]  # a unit seen once has a deviation of exactly 0
    unit_mean = total / np.maximum(count, 1)
    deviation = (values - unit_mean[unit])[several]
    within = qq_panel("within", deviation, int((count >= 2).sum()), name, lang, **options)
    return QqBetweenWithinData(
        variable=name, automatic=found.automatic, between=between, within=within, window=window
    )
