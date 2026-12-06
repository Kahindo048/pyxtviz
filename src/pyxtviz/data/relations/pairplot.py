"""``pyxtviz.data.pairplot``: everything the matrix of scatter plots of some variables needs.

For each variable, a histogram of all its values; for each pair, the overall, between and within
correlations (:mod:`pyxtviz.data._correlations`, those of ``PanelData.xtcorr``), the points of the
observations and the points of the unit means (one per unit, over the rows where both variables are
observed).  The correlations and the means use every row; the points of the observations are those
of at most ``MAX_POINTS`` rows chosen at random (seed 0) when the panel has more, so that a
million-row panel draws in a second.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import require_two_variables, resolve_variables
from pyxtviz.data._correlations import correlation_matrices
from pyxtviz.data._results import Result
from pyxtviz.data.relations.scatter import split_pair

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["AUTO_VARIABLES", "BINS", "MAX_POINTS", "PairplotData", "pairplot"]

#: Variables drawn when the call names none (a matrix of 5 by 5 is about the most that reads).
AUTO_VARIABLES: Final = 5

#: Observations whose points are drawn at most (the statistics always use all of them).
MAX_POINTS: Final = 20_000

#: Bars of the histogram of each variable.
BINS: Final = 20


@dataclass(frozen=True)
class PairplotData(Result):
    """What ``pairplot`` draws.

    Attributes
    ----------
    names
        The variables, in the order asked.
    corr, n
        ``{"overall", "between", "within": (k, k) matrix}`` of correlations and the points behind
        each (see :class:`pyxtviz.data._correlations.Correlations`).
    sample
        ``(m, k)`` values of the rows whose points are drawn (``NaN`` where missing).
    between
        ``{(i, j): (x, y)}`` for ``i > j``: the unit means of variable ``j`` (horizontal) and
        variable ``i`` (vertical), over the rows where both are observed.
    hist_counts, hist_edges
        ``(k, BINS)`` counts and ``(k, BINS + 1)`` edges of the histogram of each variable.
    n_obs
        Rows of the panel, and ``n_drawn`` the rows whose points are drawn.
    automatic
        Whether the call named no variable and these were chosen.
    """

    names: tuple[str, ...]
    corr: dict[str, FloatArray]
    n: dict[str, FloatArray]
    sample: FloatArray
    between: dict[tuple[int, int], tuple[FloatArray, FloatArray]]
    hist_counts: IntArray
    hist_edges: FloatArray
    n_obs: int
    n_drawn: int
    automatic: bool = False

    @property
    def sampled(self) -> bool:
        """Whether the points of the observations are those of a sample of the rows."""
        return self.n_drawn < self.n_obs

    def to_frame(self) -> pd.DataFrame:
        """Return the three correlation matrices, one block of rows per kind.

        Returns
        -------
        pandas.DataFrame
            Rows ``(kind, variable)``, one column per variable.
        """
        import pandas as pd

        return pd.concat(
            {
                kind: pd.DataFrame(matrix, index=self.names, columns=self.names)
                for kind, matrix in self.corr.items()
            },
            names=["kind", "variable"],
        )


def pairplot(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    lang: Lang | None = None,
) -> PairplotData:
    """Compute the correlations, histograms and points of a matrix of scatter plots.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        At least two columns or Stata-style terms; when omitted, the first numeric variables that
        change over time (at most five, with a warning if there are more).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    PairplotData
        The numbers behind the figure.

    Raises
    ------
    VizError
        If fewer than two variables are given or can be chosen.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    found = resolve_variables(
        panel, variables=variables, auto="variables", limit=AUTO_VARIABLES, lang=lang
    )
    names = require_two_variables(found, lang)
    arrays = found.arrays
    values = np.asarray(found.values("variables"))
    k = len(names)
    result = correlation_matrices(names, values, arrays.unit_of_row, arrays.n_units)

    between: dict[tuple[int, int], tuple[FloatArray, FloatArray]] = {}
    for i in range(k):
        for j in range(i):
            part = split_pair(
                values[:, j], values[:, i], arrays.unit_of_row, arrays.n_units, "between"
            )
            between[(i, j)] = (part.x, part.y)
    counts = np.zeros((k, BINS), dtype=np.int64)
    edges = np.zeros((k, BINS + 1))
    for j in range(k):
        seen = values[~np.isnan(values[:, j]), j]
        if seen.size:
            counts[j], edges[j] = np.histogram(seen, bins=BINS)
    n_obs = values.shape[0]
    if n_obs > MAX_POINTS:
        rows = np.sort(np.random.default_rng(0).choice(n_obs, size=MAX_POINTS, replace=False))
        drawn = values[rows]
    else:
        drawn = values
    return PairplotData(
        names=names,
        corr=result.corr,
        n=result.n,
        sample=drawn,
        between=between,
        hist_counts=counts,
        hist_edges=edges,
        n_obs=n_obs,
        n_drawn=int(drawn.shape[0]),
        automatic=found.automatic,
    )
