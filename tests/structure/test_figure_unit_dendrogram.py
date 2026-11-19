"""The figure ``unit_dendrogram``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("unit_dendrogram")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 3)
    assert spec.default_sample == 40 and spec.gallery[0].args == ("growth",)


def test_there_is_a_link_per_merge_at_the_distances_of_the_tree() -> None:
    ax = xv.unit_dendrogram(PANEL, "growth")
    result = data.unit_dendrogram(PANEL, "growth")
    (links,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    segments = links.get_segments()
    assert len(segments) == 39 == result.linkage.shape[0]
    np.testing.assert_allclose([s[:, 0] for s in segments], result.dcoord)
    assert max(s[:, 0].max() for s in segments) == pytest.approx(result.linkage[:, 2].max())


def test_the_leaves_are_named_in_colour_by_cluster_and_the_tree_is_cut_by_a_dashed_line() -> None:
    ax = xv.unit_dendrogram(PANEL, "growth", highlight=["C03"])
    result = data.unit_dendrogram(PANEL, "growth", highlight=["C03"])
    names = ax.get_yticklabels()
    assert [t.get_text() for t in names] == list(result.labels)
    assert len({t.get_color() for t in names}) == result.k == 4
    cut = [ln for ln in ax.lines if ln.get_linestyle() == "--"]
    assert cut[0].get_xdata()[0] == pytest.approx(result.cut)
    assert [t.get_text() for t in names if t.get_fontweight() == "bold"] == ["C03"]
    assert ax.get_ylim()[0] > ax.get_ylim()[1]


def test_the_note_the_title_and_the_axis_are_named() -> None:
    ax = xv.unit_dendrogram(PANEL, "growth")
    assert ax.get_xlabel() == "Distance between trajectories"
    assert ax.get_title() == "Units with similar trajectories of growth"
    assert ax.get_title(loc="right") == "40 of 60 units (seed 0)"
    assert [t.get_text() for t in ax.texts] == [
        "4 clusters; distance: root mean square difference of standardised trajectories"
    ]
    levels = xv.unit_dendrogram(PANEL, "growth", shape=False)
    assert "of trajectories" in levels.texts[0].get_text()


def test_the_number_of_clusters_reaches_the_computation() -> None:
    ax = xv.unit_dendrogram(PANEL, "growth", k=2)
    assert len({t.get_color() for t in ax.get_yticklabels()}) == 2


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.unit_dendrogram(PANEL, "growth", lang="fr")
    assert ax.get_xlabel() == "Distance entre les trajectoires"
    assert ax.get_title() == "Unités aux trajectoires voisines de growth"
    assert xv.unit_dendrogram(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.unit_dendrogram(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of clusters from 1 to 12"):
        xv.unit_dendrogram(PANEL, "growth", k=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.unit_dendrogram(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.unit_dendrogram(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
