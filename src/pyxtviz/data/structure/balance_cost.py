"""``pyxtviz.data.balance_cost``: what each way of balancing the panel keeps.

The numbers are those of ``PanelData.balance_cost()`` of ``pyxtpanel``: the units and observations
kept when only units with at least ``k`` observations stay (the panel is still unbalanced), and
those kept by the best window of consecutive periods of each length (which gives a balanced
panel), with the largest balanced block.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import FloatArray, IntArray, Lang

from pyxtviz.data._common import require_panel_data
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["BalanceCostData", "balance_cost"]


@dataclass(frozen=True)
class BalanceCostData(Result):
    """What ``balance_cost`` draws.

    Attributes
    ----------
    k, units_share, obs_share
        For each minimum length ``k``: the share of units and of observations kept.
    lengths, window_units_share, window_obs_share
        For each window length (in periods): the share of units and of observations the best
        window of that length keeps.
    block_units, block_periods, block_obs
        The largest balanced block (most observations): units, periods and observations.
    n_obs
        Observations of the panel.
    """

    k: IntArray
    units_share: FloatArray
    obs_share: FloatArray
    lengths: IntArray
    window_units_share: FloatArray
    window_obs_share: FloatArray
    block_units: int
    block_periods: int
    block_obs: int
    n_obs: int

    @property
    def block_share(self) -> float:
        """Share of the observations of the panel held by the largest balanced block."""
        return self.block_obs / self.n_obs

    def to_frame(self) -> pd.DataFrame:
        """Return the curves by minimum length ``k``.

        Returns
        -------
        pandas.DataFrame
            Indexed by ``k``: ``units_share`` and ``obs_share``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"units_share": self.units_share, "obs_share": self.obs_share},
            index=pd.Index(self.k, name="k"),
        )


def balance_cost(panel: Any, *, lang: Lang | None = None) -> BalanceCostData:
    """Compute what each minimum length and each balanced window keeps.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    BalanceCostData
        The numbers behind the figure.

    Raises
    ------
    VizError
        If ``panel`` is not a ``PanelData``.
    """
    cost = require_panel_data(panel, "balance_cost", lang).balance_cost()
    big = cost.largest
    return BalanceCostData(
        k=cost.thresholds.index.to_numpy(),
        units_share=cost.thresholds["units_share"].to_numpy(),
        obs_share=cost.thresholds["obs_share"].to_numpy(),
        lengths=cost.windows.index.to_numpy(),
        window_units_share=cost.windows["units_share"].to_numpy(),
        window_obs_share=cost.windows["obs_share"].to_numpy(),
        block_units=int(big.n_units),
        block_periods=int(big.n_periods),
        block_obs=int(big.n_obs),
        n_obs=int(cost.n_obs),
    )
