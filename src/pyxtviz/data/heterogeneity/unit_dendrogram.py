"""``pyxtviz.data.unit_dendrogram``: which units have trajectories that are close (clustering tree).

The units are compared by their trajectory of the variable.  The distance between two units is the
root mean square difference of their values over the periods in which both are observed (at least
``MIN_COMMON`` of them; a pair with fewer is as far apart as the farthest pair).  With
``shape=True`` (default) each trajectory is first standardised by its own mean and standard
deviation, so that units with the same *shape* but different levels are close; with ``shape=False``
the levels are compared.  Units seen in fewer than ``MIN_COMMON`` periods are left out.  The tree is
built by average linkage (``scipy.cluster.hierarchy``); ``k`` clusters are cut from it.  A panel
with many units uses a reproducible sample of ``DEFAULT_SAMPLE`` (a tree of hundreds of leaves is
unreadable and its distances grow with the square of the number of units).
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
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import squareform

from pyxtviz._errors import VizError
from pyxtviz.data._common import UnitSelection, resolve_time, resolve_variables, select_units
from pyxtviz.data._grids import period_positions, unit_period_grid
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["DEFAULT_SAMPLE", "MIN_COMMON", "UnitDendrogramData", "unit_dendrogram"]

#: Units in the tree when the panel has more and the call does not say.
DEFAULT_SAMPLE: Final = 40

#: Periods two units must share for their distance to be computed.
MIN_COMMON: Final = 3

register_messages(
    "viz",
    {
        "viz.option.ud_k": {
            "en": "k={k!r}: give a whole number of clusters from 1 to 12.",
            "fr": "k={k!r} : donnez un nombre entier de groupes de 1 à 12.",
        },
        "viz.option.ud_few": {
            "en": "only {n} unit(s) of {name!r} are observed in {minimum} periods or more: at "
            "least 3 are needed to build a tree.",
            "fr": "seule(s) {n} unité(s) de {name!r} sont observées sur {minimum} périodes ou plus "
            ": il en faut au moins 3 pour construire un arbre.",
        },
    },
)


@dataclass(frozen=True)
class UnitDendrogramData(Result):
    """What ``unit_dendrogram`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical).
    automatic
        Whether the call named no variable and this one was chosen.
    shape
        Whether the trajectories were standardised.
    selection
        The units in the tree and how they were chosen.
    codes, labels
        Code and identifier of each unit of the tree, in the order of the leaves (from the first
        to the last row of the drawing).
    cluster
        Cluster (``1..k``) of each leaf, in the order of ``labels``.
    linkage
        The ``(n - 1, 4)`` linkage matrix of ``scipy.cluster.hierarchy``.
    icoord, dcoord
        The ``(n - 1, 4)`` coordinates of the links as ``scipy`` draws them (leaves at 5, 15,
        25...; the height is the distance).
    cut
        Height at which the tree is cut into ``k`` clusters.
    k
        Number of clusters.
    n_units, n_total
        Units in the tree, and units of the panel.
    """

    variable: str
    automatic: bool
    shape: bool
    selection: UnitSelection
    codes: IntArray
    labels: np.ndarray
    cluster: IntArray
    linkage: FloatArray
    icoord: FloatArray
    dcoord: FloatArray
    cut: float
    k: int
    n_units: int
    n_total: int

    def to_frame(self) -> pd.DataFrame:
        """Return the cluster of each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit in the order of the leaves (index ``unit``): ``cluster``.
        """
        import pandas as pd

        return pd.DataFrame({"cluster": self.cluster}, index=pd.Index(self.labels, name="unit"))


def _distances(grid: FloatArray) -> FloatArray:
    """Root mean square distance between the rows of a grid over their common observed columns."""
    seen = np.isfinite(grid)
    filled = np.where(seen, grid, 0.0)
    mask = seen.astype(float)
    squares = filled**2
    common = mask @ mask.T
    total = squares @ mask.T + mask @ squares.T - 2.0 * (filled @ filled.T)
    with np.errstate(invalid="ignore", divide="ignore"):
        distance = np.sqrt(np.maximum(total, 0.0) / common)
    distance[common < MIN_COMMON] = np.nan
    return distance


def unit_dendrogram(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    k: int = 4,
    shape: bool = True,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    time: Any = None,
    lang: Lang | None = None,
) -> UnitDendrogramData:
    """Cluster the units by the closeness of their trajectories.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when omitted, the first numeric variable that changes
        over time.
    k
        Clusters cut from the tree, from 1 to 12 (default 4).
    shape
        Standardise each trajectory first (default ``True``).
    units, sample, seed, highlight
        The units in the tree (see :func:`pyxtviz.data._common.select_units`); by default a
        reproducible sample of :data:`DEFAULT_SAMPLE` among the units observed often enough.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitDendrogramData
        The tree and the clusters.

    Raises
    ------
    VizError
        If ``k`` is not a whole number from 1 to 12, or fewer than 3 units are observed often
        enough.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or not 1 <= k <= 12:
        key = "viz.option.ud_k"
        raise VizError(message(key, lang, k=k), key=key)
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    name = found.names("variable")[0]
    window = resolve_time(panel, arrays, time, lang=lang)
    y = arrays.values[:, 0]
    positions = period_positions(arrays.time_index, window.mask)
    seen = window.mask & np.isfinite(y)
    count = np.bincount(arrays.unit_of_row[seen], minlength=arrays.n_units)
    eligible = count >= MIN_COMMON
    if int(eligible.sum()) < 3:
        key = "viz.option.ud_few"
        raise VizError(
            message(key, lang, n=int(eligible.sum()), name=name, minimum=MIN_COMMON), key=key
        )
    selection = select_units(
        arrays,
        units=units,
        sample=sample,
        seed=seed,
        highlight=highlight,
        default_sample=DEFAULT_SAMPLE,
        values=np.where(seen, y, np.nan),
        eligible=eligible,
        lang=lang,
    )
    codes = selection.codes[eligible[selection.codes]]
    if codes.size < 3:
        key = "viz.option.ud_few"
        raise VizError(
            message(key, lang, n=int(codes.size), name=name, minimum=MIN_COMMON), key=key
        )
    grid = unit_period_grid(y, arrays.unit_of_row, arrays.time_index, window.mask, codes, positions)
    if shape:
        mean = np.nanmean(grid, axis=1, keepdims=True)
        with np.errstate(invalid="ignore"):
            spread = np.nanstd(grid, axis=1, keepdims=True)
        grid = np.where(spread > 0, (grid - mean) / np.where(spread > 0, spread, 1.0), 0.0 * grid)
    distance = _distances(grid)
    worst = float(np.nanmax(distance)) if np.isfinite(distance).any() else 1.0
    distance = np.where(np.isfinite(distance), distance, worst)
    np.fill_diagonal(distance, 0.0)
    distance = (distance + distance.T) / 2.0
    tree = linkage(squareform(distance, checks=False), method="average")
    layout = dendrogram(tree, no_plot=True)
    leaves = np.asarray(layout["leaves"], dtype=np.int64)
    kk = int(min(k, codes.size))
    cluster = fcluster(tree, t=kk, criterion="maxclust")
    top = float(tree[-1, 2])
    if kk == 1:
        cut = top * 1.05  # above the root: one cluster
    elif kk == codes.size:
        cut = float(tree[0, 2]) / 2  # below the first merge: every unit alone
    else:
        cut = float((tree[-kk, 2] + tree[-(kk - 1), 2]) / 2)  # between the kept and the cut merges
    return UnitDendrogramData(
        variable=name,
        automatic=found.automatic,
        shape=bool(shape),
        selection=selection,
        codes=codes[leaves].astype(np.int64),
        labels=arrays.unit_labels[codes][leaves],
        cluster=cluster[leaves].astype(np.int64),
        linkage=tree,
        icoord=np.asarray(layout["icoord"], dtype=float),
        dcoord=np.asarray(layout["dcoord"], dtype=float),
        cut=cut,
        k=kk,
        n_units=int(codes.size),
        n_total=arrays.n_units,
    )
