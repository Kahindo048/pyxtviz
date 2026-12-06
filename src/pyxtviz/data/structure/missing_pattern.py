"""``pyxtviz.data.missing_pattern``: which variables are missing together, and how often.

Each observation (row) has a *pattern*: the set of variables that are missing on it.  The rows are
grouped by pattern and counted; the pattern "nothing is missing" is not a pattern, it is counted
apart (``n_complete``).  Variables that are never missing in the window are left out of the
patterns (they would be a column of empty dots) and named in ``complete_variables``.  Only the
``MAX_PATTERNS`` most frequent patterns are kept; the rows of the others are counted in
``n_other`` and the number of those patterns in ``n_other_patterns``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, IntArray, Lang

from pyxtviz.data._common import all_numeric_variables, resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_PATTERNS", "MissingPatternData", "missing_pattern"]

#: Most patterns drawn (the other ones are gathered in a count).
MAX_PATTERNS: Final = 15


@dataclass(frozen=True)
class MissingPatternData(Result):
    """What ``missing_pattern`` draws.

    Attributes
    ----------
    names
        The variables that are missing somewhere, the most often missing first.
    patterns
        ``(n_patterns, n_variables)`` boolean: ``True`` where the variable is missing in the
        pattern; the most frequent pattern first.
    counts
        Rows of each pattern.
    n_rows
        Rows of the window.
    n_complete
        Rows where none of the variables is missing.
    n_other, n_other_patterns
        Rows, and number, of the less frequent patterns that are not drawn.
    n_missing
        Missing values of each variable (all patterns).
    complete_variables
        The variables never missing in the window.
    automatic
        Whether the variables were chosen (the call named none).
    """

    names: tuple[str, ...]
    patterns: np.ndarray
    counts: IntArray
    n_rows: int
    n_complete: int
    n_other: int
    n_other_patterns: int
    n_missing: IntArray
    complete_variables: tuple[str, ...]
    automatic: bool = False

    @property
    def any_missing(self) -> bool:
        """Whether any value of the window is missing."""
        return bool(self.names)

    def to_frame(self) -> pd.DataFrame:
        """Return the patterns drawn as a table.

        Returns
        -------
        pandas.DataFrame
            One row per pattern: a boolean column per variable (``True`` = missing) and ``rows``.
        """
        import pandas as pd

        frame = pd.DataFrame(self.patterns, columns=list(self.names))
        frame["rows"] = self.counts
        return frame


def missing_pattern(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> MissingPatternData:
    """Count the rows by pattern of missing variables.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    MissingPatternData
        The patterns and their counts.

    Raises
    ------
    VizError
        If the panel has no numeric variable or the time window holds no observation.
    """
    asked = variables if variables is not None else all_numeric_variables(panel, lang=lang)
    found = resolve_variables(panel, variables=asked, lang=lang)
    window = resolve_time(panel, found.arrays, time, lang=lang)
    missing = np.isnan(found.values("variables"))[window.mask]  # (rows, variables)
    n_rows = int(missing.shape[0])
    per_variable = missing.sum(axis=0).astype(np.int64)
    names = found.names("variables")
    order = np.argsort(-per_variable, kind="stable")
    kept = [int(i) for i in order if per_variable[i] > 0]
    complete = tuple(names[i] for i in range(len(names)) if per_variable[i] == 0)
    empty = np.zeros((0, len(kept)), dtype=bool)
    if not kept:
        return MissingPatternData(
            names=(),
            patterns=empty,
            counts=np.zeros(0, dtype=np.int64),
            n_rows=n_rows,
            n_complete=n_rows,
            n_other=0,
            n_other_patterns=0,
            n_missing=np.zeros(0, dtype=np.int64),
            complete_variables=complete,
            automatic=variables is None,
        )
    block = missing[:, kept]
    unique, counts = np.unique(block, axis=0, return_counts=True)
    is_complete = ~unique.any(axis=1)
    n_complete = int(counts[is_complete].sum())
    unique, counts = unique[~is_complete], counts[~is_complete].astype(np.int64)
    # most frequent first; among equals, the fewest missing variables, then the order of the columns
    ranking = np.lexsort(
        (*[unique[:, j] for j in range(unique.shape[1] - 1, -1, -1)], unique.sum(axis=1), -counts)
    )
    unique, counts = unique[ranking], counts[ranking]
    shown = min(MAX_PATTERNS, counts.size)
    return MissingPatternData(
        names=tuple(names[i] for i in kept),
        patterns=unique[:shown],
        counts=counts[:shown],
        n_rows=n_rows,
        n_complete=n_complete,
        n_other=int(counts[shown:].sum()),
        n_other_patterns=int(counts.size - shown),
        n_missing=per_variable[kept],
        complete_variables=complete,
        automatic=variables is None,
    )
