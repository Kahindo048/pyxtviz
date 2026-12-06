"""``pyxtviz.data.cd_histogram``: how the correlations between pairs of units are distributed.

The correlation of every two units of the units drawn, each pair over the periods in which both
are observed (see :mod:`pyxtviz.data.cd_heatmap`, which this uses), counted in ``N_BINS`` equal bins
from -1 to 1, with the summary the Pesaran CD test makes of them: the mean correlation, the mean of
its absolute value and the CD statistic with its p-value.  Without cross-sectional dependence the
correlations are spread symmetrically around 0; a histogram shifted to one side, or with a heavy
tail, shows a common shock or clusters of units.  A sample of ``DEFAULT_SAMPLE`` units is used
when the panel has more (the histogram needs no more); the units named in ``highlight`` are always
in, and the correlation of each of them with the others is kept apart.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import UnitSelection
from pyxtviz.data._results import Result
from pyxtviz.data._unit_pairs import MIN_OVERLAP
from pyxtviz.data.diagnostics.cd_heatmap import MAX_UNITS, cd_heatmap

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "MAX_UNITS", "N_BINS", "CdHistogramData", "cd_histogram"]

#: Units used when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 300

#: Bins of the histogram, from -1 to 1.
N_BINS: Final = 40


@dataclass(frozen=True)
class CdHistogramData(Result):
    """What ``cd_histogram`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units drawn and how they were chosen.
    edges, counts
        The ``N_BINS + 1`` edges of the bins, and the pairs of units in each.
    average, average_abs, cd, pvalue
        Mean correlation, mean absolute correlation, Pesaran's CD statistic and its p-value.
    n_units, n_pairs, n_possible_pairs, min_overlap
        Units used, pairs with a correlation, pairs there are, and the common periods a pair
        needs.
    share_positive
        Share of the correlations above 0.
    highlight_labels, highlight_corr
        The units named in ``highlight`` that were used, and for each the correlations with the
        other units (``NaN`` where the pair has too few common periods).
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    edges: FloatArray
    counts: IntArray
    average: float
    average_abs: float
    cd: float
    pvalue: float
    n_units: int
    n_pairs: int
    n_possible_pairs: int
    min_overlap: int
    share_positive: float
    highlight_labels: np.ndarray
    highlight_corr: FloatArray

    def to_frame(self) -> pd.DataFrame:
        """Return the histogram.

        Returns
        -------
        pandas.DataFrame
            One row per bin: ``left``, ``right`` and ``pairs``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"left": self.edges[:-1], "right": self.edges[1:], "pairs": self.counts}
        )


def cd_histogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    min_overlap: int = MIN_OVERLAP,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> CdHistogramData:
    """Count the pairs of units by their correlation, and compute the CD statistic.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units, sample, seed, highlight
        The units to use (see :func:`pyxtviz.data._common.select_units`); by default every unit,
        or a reproducible sample of :data:`DEFAULT_SAMPLE` when there are more.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CdHistogramData
        The histogram of the correlations and the summary statistics.

    Raises
    ------
    VizError
        If ``min_overlap`` is invalid, more than :data:`MAX_UNITS` units are asked for, fewer than
        3 units have a value, or an option of the units or the time is invalid.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    asked = DEFAULT_SAMPLE if units is None and sample is None else sample
    heat = cd_heatmap(
        panel,
        variable,
        min_overlap=min_overlap,
        units=units,
        sample=asked,
        seed=seed,
        highlight=highlight,
        time=time,
        lang=lang,
    )
    dependence = heat.dependence
    n = heat.labels.size
    upper = dependence.corr[np.triu_indices(n, k=1)]
    pairs = upper[np.isfinite(upper)]
    edges = np.linspace(-1.0, 1.0, N_BINS + 1)
    counts = np.histogram(np.clip(pairs, -1.0, 1.0), bins=edges)[0].astype(np.int64)
    rows = heat.highlight
    shown = np.array(
        [dependence.corr[row, np.flatnonzero(np.arange(n) != row)] for row in rows.tolist()]
    ).reshape(rows.size, max(n - 1, 0))
    return CdHistogramData(
        variable=heat.variable,
        automatic=heat.automatic,
        selection=heat.selection,
        edges=edges,
        counts=counts,
        average=dependence.average,
        average_abs=dependence.average_abs,
        cd=dependence.cd,
        pvalue=dependence.pvalue,
        n_units=n,
        n_pairs=int(pairs.size),
        n_possible_pairs=n * (n - 1) // 2,
        min_overlap=dependence.min_overlap,
        share_positive=float((pairs > 0).mean()) if pairs.size else float("nan"),
        highlight_labels=heat.labels[rows],
        highlight_corr=shown,
    )
