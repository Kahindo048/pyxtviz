"""``pyxtviz.data.cd_heatmap``: which units move together (dependence between the units).

The matrix of the correlations between every two units of the units drawn (up to
``DEFAULT_SAMPLE``, a reproducible sample beyond), each pair over the periods in which both are
observed, and the summary that the Pesaran CD test makes of it: the mean correlation, the mean of
its absolute value and the CD statistic with its p-value.  Under cross-sectional independence the
correlations are around 0 and the statistic is close to a standard normal; a block of strongly
correlated units is a common shock or a cluster.

The statistic is that of ``PanelData.cross_section_dependence(variable, test="pesaran_cd")`` of
``pyxtpanel`` when the same units are used; unlike that test, a panel in which some pair of units
has too few common periods is not refused: the pair is left blank and the statistic is that of the
pairs that remain.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import (
    TimeWindow,
    UnitSelection,
    resolve_time,
    resolve_variables,
    select_units,
)
from pyxtviz.data._results import Result
from pyxtviz.data._unit_pairs import (
    MIN_OVERLAP,
    CrossSectionDependence,
    cross_section_dependence,
    wide_matrix,
)

if TYPE_CHECKING:
    import pandas as pd

__all__ = [
    "DEFAULT_SAMPLE",
    "MAX_UNITS",
    "SORTS",
    "CdHeatmapData",
    "cd_heatmap",
]

#: Units drawn when the panel has more and the call does not say (every unit up to this many).
DEFAULT_SAMPLE: Final = 60

#: The most units a call may ask for (the matrix has the square of this many cells).
MAX_UNITS: Final = 3_000

#: The orders of the units.
SORTS: Final = ("unit", "correlation")

register_messages(
    "viz",
    {
        "viz.option.cdh_sort": {
            "en": "sort must be 'unit' or 'correlation', got {sort!r}.",
            "fr": "sort doit valoir 'unit' ou 'correlation', reçu {sort!r}.",
        },
        "viz.option.cdh_overlap": {
            "en": "min_overlap must be a whole number of at least 2, got {value!r}.",
            "fr": "min_overlap doit être un entier d'au moins 2, reçu {value!r}.",
        },
        "viz.option.cdh_too_many": {
            "en": "{n} units would make a matrix of {cells:,} cells; draw at most {limit:,} units "
            "(sample=, units=).",
            "fr": "{n} unités feraient une matrice de {cells:,} cellules ; dessinez au plus "
            "{limit:,} unités (sample=, units=).",
        },
        "viz.option.cdh_few": {
            "en": "a map of the correlations between units needs at least 3 units with "
            "values, got {n}.",
            "fr": "une carte des corrélations entre unités demande au moins 3 unités avec des "
            "valeurs, reçu {n}.",
        },
    },
)


@dataclass(frozen=True)
class CdHeatmapData(Result):
    """What ``cd_heatmap`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    selection
        The units chosen and how (sample, seed, highlighted units).
    labels
        Identifier of the unit of each row and column, in the order drawn.
    dependence
        The matrix of correlations, the overlaps and the summary statistics (see
        :class:`pyxtviz.data._unit_pairs.CrossSectionDependence`).
    highlight
        Rows (positions in ``labels``) of the units to mark.
    window
        The part of the calendar used.
    """

    variable: str
    automatic: bool
    selection: UnitSelection
    labels: np.ndarray
    dependence: CrossSectionDependence
    highlight: IntArray
    window: TimeWindow

    @property
    def corr(self) -> FloatArray:
        """``(n, n)`` correlations, in the order drawn."""
        return self.dependence.corr

    @property
    def n_units(self) -> int:
        """Units on the map."""
        return int(self.labels.size)

    @property
    def n_possible_pairs(self) -> int:
        """Pairs of units there are, with a correlation or not."""
        return self.n_units * (self.n_units - 1) // 2

    def to_frame(self) -> pd.DataFrame:
        """Return the correlation matrix as a table.

        Returns
        -------
        pandas.DataFrame
            One row and one column per unit, in the order drawn.
        """
        import pandas as pd

        index = pd.Index(self.labels, name="unit")
        return pd.DataFrame(self.corr, index=index, columns=index)


def _check(
    sort: Any, min_overlap: Any, lang: Lang | None
) -> tuple[Literal["unit", "correlation"], int]:
    """Check ``sort`` and ``min_overlap``."""
    if sort not in SORTS:
        key = "viz.option.cdh_sort"
        raise VizError(message(key, lang, sort=sort), key=key)
    if (
        isinstance(min_overlap, bool)
        or not isinstance(min_overlap, (int, np.integer))
        or min_overlap < 2
    ):
        key = "viz.option.cdh_overlap"
        raise VizError(message(key, lang, value=min_overlap), key=key)
    return ("unit" if sort == "unit" else "correlation"), int(min_overlap)


def cd_heatmap(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    sort: Literal["unit", "correlation"] = "unit",
    min_overlap: int = MIN_OVERLAP,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> CdHeatmapData:
    """Compute the correlations between the units and the CD statistic that sums them up.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    sort
        ``"unit"`` (default: the order of the panel) or ``"correlation"`` (the unit most
        correlated with the others first, by mean correlation).
    min_overlap
        Common periods a pair needs to have a correlation (at least 2, default 3).
    units, sample, seed, highlight
        The units to draw (see :func:`pyxtviz.data._common.select_units`); by default every unit,
        or a reproducible sample of :data:`DEFAULT_SAMPLE` when there are more.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    CdHeatmapData
        The correlations, the order of the units and the summary statistics.

    Raises
    ------
    VizError
        If ``sort`` or ``min_overlap`` is invalid, more than :data:`MAX_UNITS` units are asked
        for, fewer than 3 units have a value, or an option of the units or the time is invalid.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    order, overlap_needed = _check(sort, min_overlap, lang)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    y = arrays.values[:, 0]
    window = resolve_time(panel, arrays, time, lang=lang)
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(window.mask, y, np.nan),
        lang=lang,
    )
    if selection.n_shown > MAX_UNITS:
        key = "viz.option.cdh_too_many"
        raise VizError(
            message(key, lang, n=selection.n_shown, cells=selection.n_shown**2, limit=MAX_UNITS),
            key=key,
        )
    keep = window.mask & selection.row_mask(arrays.unit_of_row) & np.isfinite(y)
    codes = selection.codes
    row_of_code = np.full(arrays.n_units, -1, dtype=np.int64)
    row_of_code[codes] = np.arange(codes.size)
    wide = wide_matrix(
        row_of_code[arrays.unit_of_row].clip(min=0), arrays.time_index, y, keep, codes.size
    )
    has_values = np.isfinite(wide).any(axis=1)
    if int(has_values.sum()) < 3:
        key = "viz.option.cdh_few"
        raise VizError(message(key, lang, n=int(has_values.sum())), key=key)
    codes, wide = (
        codes[has_values],
        wide[has_values],
    )  # a unit with no value has nothing to correlate
    result = cross_section_dependence(wide, overlap_needed)
    positions = np.arange(codes.size)
    if order == "correlation":
        off = result.corr.copy()
        np.fill_diagonal(off, np.nan)
        with np.errstate(all="ignore"):
            score = np.where(np.isfinite(off).any(axis=1), np.nanmean(off, axis=1), -np.inf)
        positions = np.argsort(-score, kind="stable")
        result = CrossSectionDependence(
            corr=result.corr[np.ix_(positions, positions)],
            overlap=result.overlap[np.ix_(positions, positions)],
            min_overlap=result.min_overlap,
            n_pairs=result.n_pairs,
            average=result.average,
            average_abs=result.average_abs,
            cd=result.cd,
            pvalue=result.pvalue,
        )
        codes = codes[positions]
    drawn = {int(code): row for row, code in enumerate(codes.tolist())}
    marked = np.array(
        [drawn[int(c)] for c in selection.highlight.tolist() if int(c) in drawn], dtype=np.int64
    )
    return CdHeatmapData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        selection=selection,
        labels=arrays.unit_labels[codes],
        dependence=result,
        highlight=marked,
        window=window,
    )
