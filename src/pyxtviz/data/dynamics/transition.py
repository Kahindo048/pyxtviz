"""``pyxtviz.data.transition``: the transition matrix between consecutive observations.

The numbers are those of ``PanelData.xttrans()`` of ``pyxtpanel`` (Stata's ``xttrans``): for each
value of a discrete variable at one observation, the percentage that takes each value at the unit's
next observation.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np
from pyxtpanel.extend import FloatArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import require_panel_data
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["GAPS", "TransitionData", "transition"]

#: The values of the argument ``gaps``.
GAPS: Final = ("bridge", "strict")

register_messages(
    "viz",
    {
        "viz.option.transition_variable": {
            "en": "figure 'transition' needs the name of a discrete variable, got {value!r}.",
            "fr": "la figure 'transition' a besoin du nom d'une variable discrète, reçu {value!r}.",
        },
    },
)


@dataclass(frozen=True)
class TransitionData(Result):
    """What ``transition`` draws.

    Attributes
    ----------
    variable
        Name of the variable.
    percent
        ``(n_from, n_to)`` row percentages: each row sums to 100.
    from_values, to_values
        The value of each row (before) and of each column (next).
    n_trans
        Transitions counted.
    n_bridged
        Transitions that pair observations separated by a calendar gap (bridged when
        ``gaps="bridge"``, left out when ``gaps="strict"``).
    gaps
        ``"bridge"`` or ``"strict"``.
    """

    variable: str
    percent: FloatArray
    from_values: np.ndarray
    to_values: np.ndarray
    n_trans: int
    n_bridged: int
    gaps: str

    def to_frame(self) -> pd.DataFrame:
        """Return the matrix of row percentages.

        Returns
        -------
        pandas.DataFrame
            Indexed by the earlier value (``from``), one column per next value (``to``).
        """
        import pandas as pd

        return pd.DataFrame(
            self.percent,
            index=pd.Index(self.from_values, name="from"),
            columns=pd.Index(self.to_values, name="to"),
        )


def transition(
    panel: Any,
    variable: str,
    *,
    gaps: Literal["bridge", "strict"] = "bridge",
    bins: int | Sequence[float] | None = None,
    lang: Lang | None = None,
) -> TransitionData:
    """Compute the transition matrix of a discrete variable between consecutive observations.

    Parameters
    ----------
    panel
        The declared panel (a ``pyxtpanel.PanelData``).
    variable
        A discrete variable, or a continuous one cut with ``bins``.
    gaps
        ``"bridge"`` (default, Stata): pair each observation with the unit's next row, whatever the
        calendar gap.  ``"strict"``: only pairs of consecutive periods.
    bins
        Discretize a continuous variable first: an integer ``k`` cuts it at its ``k``-quantiles, a
        list gives the cut points (see ``PanelData.xttrans``).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TransitionData
        The percentages and the counts.

    Raises
    ------
    VizError
        If ``variable`` is not a name or ``gaps`` is neither ``"bridge"`` nor ``"strict"`` (the
        message of ``pyxtpanel`` says so).
    DataError
        If the variable is not in the panel.
    """
    if not isinstance(variable, str) or not variable.strip():
        raise VizError(
            message("viz.option.transition_variable", lang, value=variable),
            key="viz.option.transition_variable",
        )
    result = require_panel_data(panel, "transition", lang).xttrans(variable, gaps=gaps, bins=bins)
    return TransitionData(
        variable=variable,
        percent=result.percent.to_numpy(),
        from_values=result.percent.index.to_numpy(),
        to_values=result.percent.columns.to_numpy(),
        n_trans=int(result.n_trans),
        n_bridged=int(result.n_bridged),
        gaps=gaps,
    )
