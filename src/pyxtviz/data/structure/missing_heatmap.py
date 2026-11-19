"""``pyxtviz.data.missing_heatmap``: where the values are missing, by variable, period or unit.

For each variable (rows of the map) the share of the observations that are missing, either in each
period of the calendar (``over="period"``: columns are periods) or for each unit (``over="unit"``:
columns are units, the most incomplete first).  The shares are those of ``PanelData.missing_report``
of ``pyxtpanel`` (its ``by_period`` table, and its ``by_unit`` table divided by ``T_i``); only the
numeric variables can be read from the panel, so a text column is not examined.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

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
from pyxtviz.data._common import all_numeric_variables, resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["OVER", "MissingHeatmapData", "missing_heatmap"]

#: What the columns of the map can be.
OVER = ("period", "unit")

register_messages(
    "viz",
    {
        "viz.option.missing_over": {
            "en": "over must be 'period' or 'unit', got {over!r}.",
            "fr": "over doit valoir 'period' ou 'unit', reçu {over!r}.",
        },
    },
)


@dataclass(frozen=True)
class MissingHeatmapData(Result):
    """What ``missing_heatmap`` draws.

    Attributes
    ----------
    names
        The variables (rows of the map), in the order asked.
    share
        ``(n_variables, n_columns)`` share of missing values, between 0 and 1; ``NaN`` for a
        period in which the panel has no observation at all.
    over
        ``"period"`` or ``"unit"``: what the columns are.
    positions
        Calendar position of each column when ``over="period"`` (every period from the first to
        the last observed of the window), else ``None``.
    labels
        Identifier of the unit of each column when ``over="unit"`` (most incomplete first), else
        ``None``.
    n_rows
        Observations behind each column (the rows of the period, or ``T_i`` of the unit).
    pct_missing
        Percentage of missing values of each variable over the whole window.
    automatic
        Whether the variables were chosen (the call named none).
    """

    names: tuple[str, ...]
    share: FloatArray
    over: str
    positions: IntArray | None
    labels: np.ndarray | None
    n_rows: IntArray
    pct_missing: FloatArray
    automatic: bool = False

    @property
    def n_columns(self) -> int:
        """Number of periods or of units."""
        return int(self.share.shape[1])

    @property
    def any_missing(self) -> bool:
        """Whether any value of the window is missing."""
        return bool(np.any(self.pct_missing > 0))

    def to_frame(self) -> pd.DataFrame:
        """Return the shares as a table.

        Returns
        -------
        pandas.DataFrame
            One row per variable, one column per period (its calendar position) or per unit.
        """
        import pandas as pd

        if self.positions is not None:
            columns = pd.Index(self.positions, name="position")
        else:
            columns = pd.Index(list(self.labels if self.labels is not None else []), name="unit")
        return pd.DataFrame(
            self.share, index=pd.Index(self.names, name="variable"), columns=columns
        )


def missing_heatmap(
    panel: ExtendedPanelLike,
    variables: str | Sequence[str] | None = None,
    *,
    over: Literal["period", "unit"] = "period",
    time: Any = None,
    lang: Lang | None = None,
) -> MissingHeatmapData:
    """Compute the share of missing values of each variable, by period or by unit.

    Parameters
    ----------
    panel
        The declared panel.
    variables
        The numeric variables to look at (default: the first 40 numeric variables of the panel,
        with a warning if there are more).
    over
        ``"period"`` (default): one column per period; ``"unit"``: one column per unit, the most
        incomplete first.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    MissingHeatmapData
        The shares of missing values behind the map.

    Raises
    ------
    VizError
        If ``over`` is not ``"period"`` or ``"unit"``, the panel has no numeric variable, or the
        time window holds no observation.
    """
    if over not in OVER:
        raise VizError(
            message("viz.option.missing_over", lang, over=over), key="viz.option.missing_over"
        )
    asked = variables
    if asked is None:
        asked = all_numeric_variables(panel, lang=lang)
    found = resolve_variables(panel, variables=asked, lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    missing = np.isnan(found.values("variables"))[window.mask].T  # (n_variables, n_rows kept)
    period = arrays.time_index[window.mask]
    unit = arrays.unit_of_row[window.mask]
    k = missing.shape[0]
    pct = 100.0 * missing.mean(axis=1)

    if over == "period":
        low = int(np.min(period))
        width = int(np.max(period)) - low + 1
        rows = np.bincount(period - low, minlength=width)
        gone = np.array([np.bincount(period - low, weights=m, minlength=width) for m in missing])
        with np.errstate(invalid="ignore", divide="ignore"):
            share = np.where(rows > 0, gone / rows, np.nan)
        return MissingHeatmapData(
            names=found.names("variables"),
            share=share,
            over=over,
            positions=np.arange(low, low + width, dtype=np.int64),
            labels=None,
            n_rows=rows.astype(np.int64),
            pct_missing=pct,
            automatic=variables is None,
        )

    rows = np.bincount(unit, minlength=arrays.n_units)
    kept = np.flatnonzero(rows > 0)
    gone = np.array([np.bincount(unit, weights=m, minlength=arrays.n_units) for m in missing])
    share = gone[:, kept] / rows[kept]
    order = np.argsort(-share.sum(axis=0) / max(k, 1), kind="stable")  # the most incomplete first
    return MissingHeatmapData(
        names=found.names("variables"),
        share=share[:, order],
        over=over,
        positions=None,
        labels=arrays.unit_labels[kept][order],
        n_rows=rows[kept][order].astype(np.int64),
        pct_missing=pct,
        automatic=variables is None,
    )
