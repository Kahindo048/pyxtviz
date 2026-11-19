"""The computation behind ``trajectory_clusters``: groups recovered by hand, and invariants."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.trajectory_clusters import MAX_MEMBERS, _distance

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def three_kinds() -> xt.PanelData:
    """30 units: 15 rise, 9 fall, 6 are humped; each with a little noise; 10 periods."""
    rng = np.random.default_rng(0)
    t = np.arange(10, dtype=float)
    kinds = {"rise": t, "fall": -t, "hump": -((t - 4.5) ** 2)}
    rows, label = [], 0
    for name, count in (("rise", 15), ("fall", 9), ("hump", 6)):
        for _ in range(count):
            level = rng.normal(scale=3.0)  # a different level and scale in each unit
            values = level + rng.uniform(1, 3) * kinds[name] + rng.normal(scale=0.05, size=10)
            rows += [(f"{name}{label}", period, v) for period, v in enumerate(values)]
            label += 1
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.trajectory_clusters(PANEL, "growth").variable == "growth"
    assert "trajectory_clusters" in data.computation_names()


def test_three_kinds_of_shapes_are_recovered_whatever_the_level_and_the_scale() -> None:
    result = data.trajectory_clusters(three_kinds(), "x", k=3)
    assert result.size.tolist() == [15, 9, 6] and result.k == 3 and result.n_units == 30
    for labels, expected in zip(result.member_labels, ("rise", "fall", "hump"), strict=True):
        assert all(str(name).startswith(expected) for name in labels)  # each cluster is one kind
    first = result.centroid[0]
    assert np.all(np.diff(first) > 0)  # the largest cluster rises
    assert np.all(np.diff(result.centroid[1]) < 0) and result.inertia < 1.0


def test_the_trajectories_are_standardised_and_the_centroids_are_their_means() -> None:
    result = data.trajectory_clusters(three_kinds(), "x", k=3)
    for members, centre in zip(result.members, result.centroid, strict=True):
        np.testing.assert_allclose(members.mean(axis=1), 0.0, atol=1e-9)
        np.testing.assert_allclose(members.std(axis=1), 1.0)
        np.testing.assert_allclose(members.mean(axis=0), centre, atol=0.1)
    raw = data.trajectory_clusters(three_kinds(), "x", k=3, shape=False)
    assert not raw.shape and np.abs(raw.members[0].mean(axis=1)).max() > 0.5  # levels are kept


def test_the_distance_uses_the_periods_a_row_has() -> None:
    grid = np.array([[1.0, 2.0, np.nan], [0.0, 0.0, 0.0]])
    centroid = np.array([[1.0, 1.0, 1.0]])
    np.testing.assert_allclose(_distance(grid, centroid)[:, 0], [1.0, 3.0])  # (2-1)^2 ; 1+1+1


def test_holes_are_filled_and_counted_and_the_result_is_reproducible() -> None:
    result = data.trajectory_clusters(PANEL, "growth")
    assert result.n_units == 60 and 0 < result.n_filled <= 60 and result.size.sum() == 60
    again = data.trajectory_clusters(PANEL, "growth")
    np.testing.assert_allclose(result.centroid, again.centroid)


def test_a_large_cluster_is_drawn_at_a_sample_of_its_members() -> None:
    result = data.trajectory_clusters(three_kinds(), "x", k=2)
    assert max(len(m) for m in result.members) <= MAX_MEMBERS
    big = data.trajectory_clusters(synthetic_panel(200, 8, seed=3), "growth", k=2)
    assert max(len(m) for m in big.members) <= MAX_MEMBERS and int(big.size.sum()) == 200


def test_the_frame_has_a_row_per_cluster() -> None:
    frame = data.trajectory_clusters(three_kinds(), "x", k=3).to_frame()
    assert frame.index.tolist() == [1, 2, 3] and frame["size"].tolist() == [15, 9, 6]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of clusters from 2 to 8"):
        data.trajectory_clusters(PANEL, "growth", k=1)
    with pytest.raises(VizError, match="donnez un nombre entier de groupes de 2 à 8"):
        data.trajectory_clusters(PANEL, "growth", k=99, lang="fr")
    tiny = xt.xtset(
        pd.DataFrame(
            {"id": [1] * 4 + [2] * 4, "t": [1, 2, 3, 4] * 2, "x": [1.0, 2, 3, 4, 4, 3, 2, 1]}
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="at least 6 are needed for 3 clusters"):
        data.trajectory_clusters(tiny, "x", k=3)
