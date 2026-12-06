"""The interactive figure ``trajectory_clusters``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_panel_per_cluster_with_its_centre_and_its_members() -> None:
    fig = xv.interactive.trajectory_clusters(PANEL, "growth", k=3)
    data = xv.data.trajectory_clusters(PANEL, "growth", k=3)
    centres = [t for t in fig.data if t.name]
    assert [t.name for t in centres] == ["cluster 1", "cluster 2", "cluster 3"]
    for trace, centroid in zip(centres, data.centroid, strict=True):
        np.testing.assert_allclose(trace.y, centroid)
    members = [t for t in fig.data if not t.name]
    for trace, lines in zip(members, data.members, strict=True):
        assert trace.y.count(None) == len(lines)


def test_each_panel_is_titled_with_its_size_and_the_axes_are_shared() -> None:
    fig = xv.interactive.trajectory_clusters(PANEL, "growth", k=3)
    data = xv.data.trajectory_clusters(PANEL, "growth", k=3)
    titles = [a.text for a in fig.layout.annotations]
    assert len(titles) == 3
    assert all(str(int(n)) in t for n, t in zip(data.size, titles, strict=True))
    assert fig.layout.xaxis2.matches == "x" and fig.layout.yaxis2.matches == "y"


def test_the_title_has_a_second_line_about_the_units_clustered() -> None:
    fig = xv.interactive.trajectory_clusters(PANEL, "growth", k=3)
    data = xv.data.trajectory_clusters(PANEL, "growth", k=3)
    assert "<br>" in fig.layout.title.text and str(data.n_units) in fig.layout.title.text


def test_an_empty_cell_of_the_grid_is_hidden() -> None:
    fig = xv.interactive.trajectory_clusters(PANEL, "growth", k=5)
    assert len([t for t in fig.data if t.name]) == 5
    assert fig.layout.xaxis6.visible is False


def test_the_shape_option_standardises_the_axis_label() -> None:
    shaped = xv.interactive.trajectory_clusters(PANEL, "growth", k=3)
    raw = xv.interactive.trajectory_clusters(PANEL, "growth", k=3, shape=False)
    (shaped_title,) = [
        a.title.text for a in (shaped.layout.yaxis, shaped.layout.yaxis2) if a.title.text
    ]
    (raw_title,) = [a.title.text for a in (raw.layout.yaxis, raw.layout.yaxis2) if a.title.text]
    assert "standard deviations" in shaped_title and raw_title == "growth"
