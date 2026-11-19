"""The computation behind ``unit_dendrogram``: by hand, and against scipy."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.unit_dendrogram import DEFAULT_SAMPLE, _distances

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """A and B rise together (B is A + 10), C falls, D is flat; five periods."""
    base = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    series = {"A": base, "B": base + 10, "C": -base, "D": np.array([3.0, 3.1, 2.9, 3.0, 3.0])}
    rows = [(u, t, v) for u, vs in series.items() for t, v in enumerate(vs, 1)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.unit_dendrogram(PANEL, "growth").variable == "growth"
    assert "unit_dendrogram" in data.computation_names()


def test_the_distance_is_the_root_mean_square_difference_over_the_common_periods() -> None:
    grid = np.array([[1.0, 2.0, 3.0, 4.0], [2.0, 4.0, np.nan, 8.0], [5.0, np.nan, np.nan, np.nan]])
    distance = _distances(grid)
    assert distance[0, 1] == pytest.approx(
        np.sqrt(((1 - 2) ** 2 + (2 - 4) ** 2 + (4 - 8) ** 2) / 3)
    )
    assert distance[0, 0] == pytest.approx(0.0, abs=1e-6)
    assert np.isnan(distance[0, 2])  # one common period: fewer than three


def test_units_with_the_same_shape_but_other_levels_are_joined_first_when_standardised() -> None:
    shape = data.unit_dendrogram(hand_panel(), "x", k=2)
    leaves = shape.labels.tolist()
    assert abs(leaves.index("A") - leaves.index("B")) == 1  # next to each other in the tree
    assert shape.shape and shape.k == 2
    by_unit = dict(zip(shape.labels, shape.cluster, strict=True))
    assert by_unit["A"] == by_unit["B"] and by_unit["A"] != by_unit["C"]
    level = data.unit_dendrogram(hand_panel(), "x", k=2, shape=False)
    assert not level.shape
    cluster = dict(zip(level.labels, level.cluster, strict=True))
    assert (
        cluster["B"] != cluster["A"] and cluster["A"] == cluster["C"] == cluster["D"]
    )  # B is 10 up


def test_the_tree_is_the_average_linkage_of_the_distances() -> None:
    result = data.unit_dendrogram(PANEL, "growth", sample=20, k=3)
    assert result.linkage.shape == (19, 4) and result.n_units == 20
    expected = linkage(
        squareform((lambda d: (d + d.T) / 2)(_full_distance(result)), checks=False), "average"
    )
    np.testing.assert_allclose(result.linkage[:, 2], expected[:, 2], rtol=1e-9)
    np.testing.assert_array_equal(
        np.sort(fcluster(expected, 3, "maxclust")), np.sort(result.cluster)
    )


def _full_distance(result) -> np.ndarray:  # type: ignore[no-untyped-def]
    frame = PANEL.frame.pivot(index="country", columns="year", values="growth")
    codes = list(result.selection.labels)
    grid = frame.loc[codes].to_numpy()
    mean, sd = np.nanmean(grid, axis=1, keepdims=True), np.nanstd(grid, axis=1, keepdims=True)
    distance = _distances((grid - mean) / sd)
    worst = np.nanmax(distance)
    distance = np.where(np.isfinite(distance), distance, worst)
    np.fill_diagonal(distance, 0.0)
    return distance


def test_the_cut_separates_the_clusters_and_the_sample_is_a_reproducible_sample() -> None:
    result = data.unit_dendrogram(PANEL, "growth")
    assert result.n_units == DEFAULT_SAMPLE == len(result.labels) and result.k == 4
    assert len(set(result.cluster.tolist())) == 4
    heights = np.sort(result.linkage[:, 2])
    assert heights[-4] < result.cut < heights[-3]  # between the kept and the cut merges
    assert data.unit_dendrogram(PANEL, "growth").labels.tolist() == result.labels.tolist()
    one = data.unit_dendrogram(PANEL, "growth", k=1)
    assert set(one.cluster.tolist()) == {1} and one.cut > one.linkage[-1, 2]


def test_a_time_window_and_named_units_are_used() -> None:
    named = data.unit_dendrogram(PANEL, "growth", units=["C03", "C05", "C07", "C09"], k=2)
    assert sorted(named.labels.tolist()) == ["C03", "C05", "C07", "C09"]
    assert data.unit_dendrogram(PANEL, "growth", time=(2000, 2005)).n_units == 40


def test_the_frame_gives_the_cluster_of_each_unit() -> None:
    frame = data.unit_dendrogram(hand_panel(), "x", k=2).to_frame()
    assert frame.index.name == "unit" and set(frame["cluster"]) == {1, 2}


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of clusters from 1 to 12"):
        data.unit_dendrogram(PANEL, "growth", k=0)
    with pytest.raises(VizError, match="donnez un nombre entier de groupes de 1 à 12"):
        data.unit_dendrogram(PANEL, "growth", k=99, lang="fr")
    two = xt.xtset(
        pd.DataFrame({"id": [1, 1, 1, 2, 2, 2], "t": [1, 2, 3] * 2, "x": [1.0, 2, 3, 3, 2, 1]}),
        "id",
        "t",
    )
    with pytest.raises(VizError, match=r"only 2 unit\(s\) of 'x'"):
        data.unit_dendrogram(two, "x")
