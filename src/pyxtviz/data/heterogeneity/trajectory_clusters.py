"""``pyxtviz.data.trajectory_clusters``: the main kinds of trajectories (k-means).

Each unit observed in at least ``MIN_SHARE`` of the periods of the window is a trajectory over the
periods from its first to its last observation; the periods in between that it misses (holes) are
filled by linear interpolation and the periods outside are left empty, so that a unit that enters
late or leaves early is compared on the periods it has.  With ``shape=True`` (default) each
trajectory is standardised by its own mean and standard deviation, so the clusters are *shapes*
(rising, falling, humped), not levels.  The trajectories are grouped by k-means (Lloyd's
algorithm, k-means++ start, the best of ``N_INIT`` starts by inertia, 2 starts beyond 20 000
units); the distance to a centroid uses the periods a unit has.  The result is reproducible
(``init_seed``).  It is a way of looking at the trajectories, not a model: clusters are always
found, whether or not the units form groups.
"""

from __future__ import annotations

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
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._grids import period_positions, unit_period_grid
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_MEMBERS", "MIN_SHARE", "N_INIT", "TrajectoryClustersData", "trajectory_clusters"]

#: Share of the periods a unit must be observed in to be clustered.
MIN_SHARE: Final = 0.5

#: Starts of k-means (the best by inertia is kept).
N_INIT: Final = 5

#: Member trajectories kept per cluster for drawing.
MAX_MEMBERS: Final = 25

register_messages(
    "viz",
    {
        "viz.option.tc_k": {
            "en": "k={k!r}: give a whole number of clusters from 2 to 8.",
            "fr": "k={k!r} : donnez un nombre entier de groupes de 2 à 8.",
        },
        "viz.option.tc_few": {
            "en": "only {n} unit(s) of {name!r} are observed in at least half of the periods: "
            "at least {minimum} are needed for {k} clusters.",
            "fr": "seule(s) {n} unité(s) de {name!r} sont observées dans au moins la moitié des "
            "périodes : il en faut au moins {minimum} pour {k} groupes.",
        },
    },
)


@dataclass(frozen=True)
class TrajectoryClustersData(Result):
    """What ``trajectory_clusters`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    shape
        Whether the trajectories were standardised.
    positions
        Calendar position of each period of the window.
    centroid
        ``(k, n_periods)`` mean trajectory of each cluster (in standard deviations when ``shape``).
    size
        Units in each cluster; the clusters are ordered by decreasing size.
    members
        For each cluster, ``(n_drawn, n_periods)`` trajectories of some of its units (at most
        ``MAX_MEMBERS``, a reproducible sample), as clustered.
    member_labels
        For each cluster, the identifiers of those units.
    inertia
        Sum of the squared distances of the units to their centroid.
    n_units, n_total, n_filled
        Units clustered, units of the panel, and clustered units that had holes filled.
    """

    variable: str
    automatic: bool
    shape: bool
    positions: IntArray
    centroid: FloatArray
    size: IntArray
    members: tuple[FloatArray, ...]
    member_labels: tuple[np.ndarray, ...]
    inertia: float
    n_units: int
    n_total: int
    n_filled: int

    @property
    def k(self) -> int:
        """Number of clusters."""
        return int(self.size.size)

    def to_frame(self) -> pd.DataFrame:
        """Return the centroid of each cluster.

        Returns
        -------
        pandas.DataFrame
            One row per cluster (index ``cluster``, from 1), one column per period, and ``size``.
        """
        import pandas as pd

        frame = pd.DataFrame(
            self.centroid,
            index=pd.Index(np.arange(1, self.k + 1), name="cluster"),
            columns=pd.Index(self.positions, name="position"),
        )
        frame.insert(0, "size", self.size)
        return frame


def _column_mean(grid: FloatArray) -> FloatArray:
    """Mean of each column over its observed values (``NaN`` for a column with none)."""
    seen = np.isfinite(grid)
    count = seen.sum(axis=0)
    total = np.where(seen, grid, 0.0).sum(axis=0)
    mean: FloatArray = np.where(count > 0, total / np.maximum(count, 1), np.nan)
    return mean


class _Rows:
    """The rows of a grid prepared once: zeros where missing, the mask, the squares."""

    def __init__(self, grid: FloatArray) -> None:
        seen = np.isfinite(grid)
        self.filled = np.where(seen, grid, 0.0)
        self.mask = seen.astype(float)
        self.squares = (self.filled**2).sum(axis=1, keepdims=True)

    def distance(self, centroid: FloatArray) -> FloatArray:
        """Squared distance of each row to each centroid over the periods the row has."""
        out: FloatArray = np.maximum(
            self.squares - 2.0 * (self.filled @ centroid.T) + self.mask @ (centroid**2).T, 0.0
        )
        return out


def _distance(grid: FloatArray, centroid: FloatArray) -> FloatArray:
    """Squared distance of each row to each centroid over the periods the row has."""
    return _Rows(grid).distance(centroid)


def _kmeans(
    grid: FloatArray, k: int, rng: np.random.Generator
) -> tuple[IntArray, FloatArray, float]:
    """One run of k-means on rows that may have empty (``NaN``) periods."""
    n = grid.shape[0]
    rows = _Rows(grid)
    fallback = _column_mean(grid)
    centroid = np.empty((k, grid.shape[1]))
    first = int(rng.integers(n))
    centroid[0] = np.where(np.isfinite(grid[first]), grid[first], fallback)
    nearest = rows.distance(centroid[:1])[:, 0]
    for j in range(1, k):  # k-means++: the next centre is far from the others
        pick = (
            int(rng.choice(n, p=nearest / nearest.sum()))
            if nearest.sum() > 0
            else int(rng.integers(n))
        )
        centroid[j] = np.where(np.isfinite(grid[pick]), grid[pick], fallback)
        nearest = np.minimum(nearest, rows.distance(centroid[j : j + 1])[:, 0])
    label = np.full(n, -1, dtype=np.int64)
    for _ in range(60):
        new = np.argmin(rows.distance(centroid), axis=1)
        if np.array_equal(new, label):
            break
        label = new
        onehot = np.zeros((n, k))
        onehot[np.arange(n), label] = 1.0
        total = onehot.T @ rows.filled
        count = onehot.T @ rows.mask
        mean = np.where(count > 0, total / np.maximum(count, 1.0), np.nan)
        centroid = np.where(np.isfinite(mean), mean, centroid)
    inertia = float(rows.distance(centroid)[np.arange(n), label].sum())
    return label, centroid, inertia


def trajectory_clusters(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 3,
    shape: bool = True,
    init_seed: int = 0,
    time: Any = None,
    lang: Lang | None = None,
) -> TrajectoryClustersData:
    """Group the units by the shape of their trajectory.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    k
        Clusters, from 2 to 8 (default 3).
    shape
        Standardise each trajectory first, so that shapes are compared (default ``True``).
    init_seed
        Seed of the starts of k-means and of the sample of members drawn.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TrajectoryClustersData
        The clusters, their mean trajectory and some of their members.

    Raises
    ------
    VizError
        If ``k`` is not a whole number from 2 to 8, or fewer than ``2 * k`` units are observed in
        half of the periods.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or not 2 <= k <= 8:
        key = "viz.option.tc_k"
        raise VizError(message(key, lang, k=k), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    positions = period_positions(arrays.time_index, window.mask)
    seen = window.mask & np.isfinite(y)
    count = np.bincount(arrays.unit_of_row[seen], minlength=arrays.n_units)
    eligible = np.flatnonzero(count >= max(2, int(np.ceil(MIN_SHARE * positions.size))))
    if eligible.size < 2 * int(k):
        key = "viz.option.tc_few"
        raise VizError(
            message(key, lang, n=int(eligible.size), name=name, minimum=2 * int(k), k=int(k)),
            key=key,
        )
    grid = unit_period_grid(
        y, arrays.unit_of_row, arrays.time_index, window.mask, eligible, positions
    )
    columns = np.arange(positions.size)
    present = np.isfinite(grid)
    first = np.argmax(present, axis=1)
    last = positions.size - 1 - np.argmax(present[:, ::-1], axis=1)
    holes = ~present & (columns[None, :] > first[:, None]) & (columns[None, :] < last[:, None])
    gappy = np.flatnonzero(holes.any(axis=1))
    for row in gappy:  # only the units with a hole are interpolated
        grid[row, holes[row]] = np.interp(
            columns[holes[row]], columns[present[row]], grid[row, present[row]]
        )
    filled = int(gappy.size)
    if shape:
        mean = np.nanmean(grid, axis=1, keepdims=True)
        spread = np.nanstd(grid, axis=1, keepdims=True)
        grid = np.where(
            np.isfinite(grid), (grid - mean) / np.where(spread > 0, spread, 1.0), np.nan
        )
    rng = np.random.default_rng(init_seed)
    best = None
    for _ in range(N_INIT if grid.shape[0] <= 20_000 else 2):
        run = _kmeans(grid, int(k), rng)
        if best is None or run[2] < best[2]:
            best = run
    assert best is not None
    label, centroid, inertia = best
    sizes = np.bincount(label, minlength=int(k))
    order = np.argsort(-sizes, kind="stable")  # the largest cluster first
    renumber = np.empty(int(k), dtype=np.int64)
    renumber[order] = np.arange(int(k))
    label = renumber[label]
    centroid = centroid[order]
    sizes = sizes[order]
    members, member_labels = [], []
    for j in range(int(k)):
        rows = np.flatnonzero(label == j)
        if rows.size > MAX_MEMBERS:
            rows = np.sort(rng.choice(rows, size=MAX_MEMBERS, replace=False))
        members.append(grid[rows])
        member_labels.append(arrays.unit_labels[eligible[rows]])
    return TrajectoryClustersData(
        variable=name,
        automatic=found.automatic,
        shape=bool(shape),
        positions=positions,
        centroid=centroid,
        size=sizes.astype(np.int64),
        members=tuple(members),
        member_labels=tuple(member_labels),
        inertia=inertia,
        n_units=int(eligible.size),
        n_total=arrays.n_units,
        n_filled=filled,
    )
