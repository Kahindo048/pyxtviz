"""``pyxtviz.data.bump_rank``: how the rank of each unit changes over time.

In every period the units observed (with a value) are ranked by the variable: rank 1 is the highest
value (or the lowest with ``ascending=True``), tied values share the best rank of their tie.  A
bump chart follows a few units, so ``n`` units are kept: the ones with the best average rank over
the periods they are ranked in (units ranked in fewer than half of the periods of the window are
not candidates), or the units named in ``follow``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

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
from pyxtviz.data._common import resolve_time, resolve_variables, select_units
from pyxtviz.data._grids import period_positions, unit_period_grid
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_UNITS", "BumpRankData", "bump_rank", "rank_rows"]

#: Units followed when the call does not say.
DEFAULT_UNITS: Final = 8

register_messages(
    "viz",
    {
        "viz.option.br_n": {
            "en": "n={n!r}: give a whole number of units from 2 to 30.",
            "fr": "n={n!r} : donnez un nombre entier d'unités de 2 à 30.",
        },
        "viz.option.br_few": {
            "en": "fewer than 2 units are ranked in a period of {name!r}: there is nothing to "
            "rank.",
            "fr": "moins de 2 unités sont classées dans une période de {name!r} : il n'y a rien à "
            "classer.",
        },
    },
)


def rank_rows(
    values: FloatArray, period: IntArray, mask: np.ndarray, *, ascending: bool = False
) -> FloatArray:
    """Rank the rows within their period, 1 for the best, ties sharing the best rank.

    Parameters
    ----------
    values
        The variable on each row (``NaN`` rows get ``NaN``).
    period
        Calendar position of each row.
    mask
        The rows to rank.
    ascending
        ``True`` to rank the lowest value first.

    Returns
    -------
    numpy.ndarray
        The rank of each row (``NaN`` for the rows not ranked).
    """
    ranked = mask & np.isfinite(values)
    rows = np.flatnonzero(ranked)
    key = values[rows] if ascending else -values[rows]
    order = np.lexsort((key, period[rows]))
    sorted_rows, sorted_period, sorted_key = rows[order], period[rows][order], key[order]
    new_period = np.ones(rows.size, dtype=bool)
    new_period[1:] = sorted_period[1:] != sorted_period[:-1]
    start = np.maximum.accumulate(np.where(new_period, np.arange(rows.size), 0))
    tie_start = new_period.copy()
    tie_start[1:] |= sorted_key[1:] != sorted_key[:-1]
    first_in_tie = np.maximum.accumulate(np.where(tie_start, np.arange(rows.size), 0))
    out = np.full(values.size, np.nan)
    out[sorted_rows] = first_in_tie - start + 1
    return out


@dataclass(frozen=True)
class BumpRankData(Result):
    """What ``bump_rank`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    ascending
        Whether the lowest value has rank 1.
    positions
        Calendar position of each period of the window.
    labels, codes
        Identifier and code of each unit followed, the best average rank first.
    rank
        ``(n_units, n_periods)`` rank of each unit followed (``NaN`` where it is not ranked).
    mean_rank
        Average rank of each unit followed.
    n_ranked
        Units ranked in each period.
    highlight
        Rows (positions in ``labels``) of the units to draw thicker.
    """

    variable: str
    automatic: bool
    ascending: bool
    positions: IntArray
    labels: np.ndarray
    codes: IntArray
    rank: FloatArray
    mean_rank: FloatArray
    n_ranked: IntArray
    highlight: IntArray

    def to_frame(self) -> pd.DataFrame:
        """Return the rank of each unit followed.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``), one column per period (its position).
        """
        import pandas as pd

        return pd.DataFrame(
            self.rank,
            index=pd.Index(self.labels, name="unit"),
            columns=pd.Index(self.positions, name="position"),
        )


def bump_rank(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    n: int = DEFAULT_UNITS,
    ascending: bool = False,
    follow: Sequence[Any] | None = None,
    bold: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> BumpRankData:
    """Rank the units in each period and follow some of them.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    n
        Units followed, from 2 to 30 (default 8): the ones with the best average rank.
    ascending
        Rank the lowest value first (default: the highest).
    follow
        A list of unit labels to follow instead of the best ``n``.
    bold
        Labels of units to draw thicker (at most three; they are followed even if not best).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    BumpRankData
        The ranks of the units followed.

    Raises
    ------
    VizError
        If ``n`` is not a whole number from 2 to 30, or fewer than two units can be ranked.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or not 2 <= n <= 30:
        key = "viz.option.br_n"
        raise VizError(message(key, lang, n=n), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    ranks = rank_rows(y, arrays.time_index, window.mask, ascending=ascending)
    ranked = np.isfinite(ranks)
    if int(ranked.sum()) < 2 or int(np.max(np.bincount(arrays.time_index[ranked]))) < 2:
        key = "viz.option.br_few"
        raise VizError(message(key, lang, name=name), key=key)
    positions = period_positions(arrays.time_index, window.mask)
    n_ranked = np.bincount(arrays.time_index[ranked] - int(positions[0]), minlength=positions.size)
    count = np.bincount(arrays.unit_of_row[ranked], minlength=arrays.n_units)
    total = np.bincount(arrays.unit_of_row[ranked], weights=ranks[ranked], minlength=arrays.n_units)
    with np.errstate(invalid="ignore", divide="ignore"):
        average = np.where(count > 0, total / np.maximum(count, 1), np.inf)
    long_enough = count >= max(1, positions.size // 2)
    candidates = np.where(long_enough, average, np.inf)
    if follow is None:
        order = np.argsort(candidates, kind="stable")
        picked = order[np.isfinite(candidates[order])][: int(n)]
        follow = [arrays.unit_labels[c] for c in picked]
    selection = select_units(arrays, units=list(follow), highlight=bold, lang=lang)
    codes = selection.codes[np.isfinite(average[selection.codes])]
    codes = codes[np.argsort(average[codes], kind="stable")]
    grid = unit_period_grid(
        ranks, arrays.unit_of_row, arrays.time_index, window.mask, codes, positions
    )
    marked = set(selection.highlight.tolist())
    highlight_rows = np.array(
        [i for i, code in enumerate(codes.tolist()) if code in marked], dtype=np.int64
    )
    return BumpRankData(
        variable=name,
        automatic=found.automatic,
        ascending=bool(ascending),
        positions=positions,
        labels=arrays.unit_labels[codes],
        codes=codes.astype(np.int64),
        rank=grid,
        mean_rank=average[codes],
        n_ranked=n_ranked.astype(np.int64),
        highlight=highlight_rows,
    )
