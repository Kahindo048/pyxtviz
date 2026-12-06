"""``pyxtviz.data.corr_heatmap``: the correlation matrices of some variables, three ways.

The overall, between-unit and within-unit correlations of ``PanelData.xtcorr`` of ``pyxtpanel``
(pairwise deletion; see :mod:`pyxtviz.data._correlations`): the same pair of variables can be
strongly related between units and not at all within them, or the other way round.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, Lang

from pyxtviz.data._common import require_two_variables, resolve_variables
from pyxtviz.data._correlations import KINDS, correlation_matrices
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["CorrHeatmapData", "corr_heatmap"]


@dataclass(frozen=True)
class CorrHeatmapData(Result):
    """What ``corr_heatmap`` draws.

    Attributes
    ----------
    names
        The variables (rows and columns of each matrix).
    corr
        ``{"overall", "between", "within": (k, k) matrix}`` of correlations, ``NaN`` where
        undefined (a constant variable, fewer than two points).
    n
        ``{kind: (k, k) matrix}`` points behind each correlation (observations for ``overall`` and
        ``within``, units for ``between``).
    automatic
        Whether the call named no variable and these were chosen.
    """

    names: tuple[str, ...]
    corr: dict[str, FloatArray]
    n: dict[str, FloatArray]
    automatic: bool = False

    def to_frame(self) -> pd.DataFrame:
        """Return the three matrices, one block of rows per kind.

        Returns
        -------
        pandas.DataFrame
            Rows ``(kind, variable)``, one column per variable.
        """
        import pandas as pd

        return pd.concat(
            {
                kind: pd.DataFrame(self.corr[kind], index=self.names, columns=self.names)
                for kind in KINDS
            },
            names=["kind", "variable"],
        )


def corr_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    lang: Lang | None = None,
) -> CorrHeatmapData:
    """Compute the overall, between and within correlations of some variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most six, with a warning if there are more).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CorrHeatmapData
        The matrices.

    Raises
    ------
    VizError
        If fewer than two variables are given or can be chosen.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variables=variables, auto="variables", lang=lang)
    names = require_two_variables(found, lang)
    arrays = found.arrays
    result = correlation_matrices(
        names, np.asarray(found.values("variables")), arrays.unit_of_row, arrays.n_units
    )
    return CorrHeatmapData(names=names, corr=result.corr, n=result.n, automatic=found.automatic)
