"""``pyxtviz.data.t_distribution``: how many periods each unit is observed, and the imbalance.

The number of periods ``T_i`` in which each unit is observed, counted by value, with the distance
from a balanced panel (every unit observed in every period of the calendar) and the two measures of
Ahrens and Pincus (1981) that ``PanelData.unbalancedness()`` of ``pyxtpanel`` gives (the same as
``plm::punbalancedness``): ``gamma = N / (Tbar * sum(1 / T_i))`` and
``nu = 1 / (N * sum((T_i / n)^2))``, both 1 for a balanced panel.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang

from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["TDistributionData", "t_distribution"]


@dataclass(frozen=True)
class TDistributionData(Result):
    """What ``t_distribution`` draws.

    Attributes
    ----------
    observed
        The distinct numbers of periods in which a unit is observed (``T_i``), increasing.
    units
        Number of units observed that many times.
    n_periods
        Periods of the calendar of the panel (first to last, every step): the ``T_i`` of a
        balanced panel.
    n_obs
        Observations of the panel.
    gamma, nu
        The two measures of Ahrens and Pincus; 1 when balanced, towards 0 as the panel gets less
        balanced.
    t_mean, t_harmonic
        Mean and harmonic mean of the ``T_i``.
    """

    observed: IntArray
    units: IntArray
    n_periods: int
    n_obs: int
    gamma: float
    nu: float
    t_mean: float
    t_harmonic: float

    @property
    def n_units(self) -> int:
        """Number of units."""
        return int(self.units.sum())

    @property
    def t_min(self) -> int:
        """Fewest periods in which a unit is observed."""
        return int(self.observed[0])

    @property
    def t_max(self) -> int:
        """Most periods in which a unit is observed."""
        return int(self.observed[-1])

    @property
    def fill_rate(self) -> float:
        """Share of the cells of the full grid (unit, period) that are observed."""
        return self.n_obs / (self.n_units * self.n_periods)

    @property
    def balanced(self) -> bool:
        """Whether every unit is observed in every period of the calendar."""
        return self.t_min == self.n_periods

    def to_frame(self) -> pd.DataFrame:
        """Return the number of units for each number of periods observed.

        Returns
        -------
        pandas.DataFrame
            One row per distinct ``T_i`` (index ``periods_observed``): ``units``, ``share`` of the
            units, and ``missing``, the periods of the calendar a unit with that many is absent.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "units": self.units,
                "share": self.units / self.n_units,
                "missing": self.n_periods - self.observed,
            },
            index=pd.Index(self.observed, name="periods_observed"),
        )


def t_distribution(panel: ExtendedPanelLike, *, lang: Lang | None = None) -> TDistributionData:
    """Count the units by the number of periods in which they are observed.

    Parameters
    ----------
    panel
        The declared panel.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TDistributionData
        The distribution of the ``T_i`` and the measures of imbalance.
    """
    arrays = panel.arrays([])
    counts = np.diff(arrays.offsets)
    n_units, n_obs = counts.size, int(counts.sum())
    observed, units = np.unique(counts, return_counts=True)
    inverse_sum = float(np.sum(1.0 / counts))
    t_mean = n_obs / n_units
    return TDistributionData(
        observed=observed.astype(np.int64),
        units=units.astype(np.int64),
        n_periods=int(np.max(arrays.time_index) - np.min(arrays.time_index) + 1),
        n_obs=n_obs,
        gamma=n_units / (t_mean * inverse_sum),
        nu=1.0 / (n_units * float(np.sum((counts / n_obs) ** 2))),
        t_mean=t_mean,
        t_harmonic=n_units / inverse_sum,
    )
