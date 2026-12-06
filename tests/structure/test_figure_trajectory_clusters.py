"""The figure ``trajectory_clusters``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from _compat import supylabel
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def clusters(fig):  # type: ignore[no-untyped-def]
    return [ax for ax in fig.axes if ax.axison]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("trajectory_clusters")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "figure", 3)
    assert spec.gallery[0].kwargs == {"k": 3}


def test_there_is_a_panel_per_cluster_with_its_mean_trajectory_in_bold() -> None:
    fig = xv.trajectory_clusters(PANEL, "growth")
    result = data.trajectory_clusters(PANEL, "growth")
    drawn = clusters(fig)
    assert len(drawn) == 3
    for ax, centre, members in zip(drawn, result.centroid, result.members, strict=True):
        thick = [ln for ln in ax.lines if ln.get_linewidth() > 2]
        np.testing.assert_allclose(thick[0].get_ydata(), centre)
        assert len([ln for ln in ax.lines if ln.get_linewidth() < 1]) == len(members)
        np.testing.assert_allclose(thick[0].get_xdata(), result.positions + 2000)


def test_the_panels_are_titled_with_their_size_and_share_their_scale() -> None:
    fig = xv.trajectory_clusters(PANEL, "growth")
    result = data.trajectory_clusters(PANEL, "growth")
    drawn = clusters(fig)
    assert [ax.get_title() for ax in drawn] == [
        f"Cluster {j + 1}: {n} units ({100 * n / 60:.0f} %)" for j, n in enumerate(result.size)
    ]
    assert len({ax.get_ylim() for ax in drawn}) == 1
    assert [s for s in result.size] == sorted(result.size, reverse=True)


def test_the_title_gives_the_units_clustered_and_the_axis_the_unit_of_measure() -> None:
    fig = xv.trajectory_clusters(PANEL, "growth")
    result = data.trajectory_clusters(PANEL, "growth")
    assert fig._suptitle.get_text().startswith(
        "Kinds of trajectories of growth\nthick: mean trajectory"
    )
    assert (
        f"60 of 60 units clustered, {result.n_filled} with holes filled" in fig._suptitle.get_text()
    )
    assert supylabel(fig) == "growth (standard deviations)"
    raw = xv.trajectory_clusters(PANEL, "growth", shape=False)
    assert supylabel(raw) == "growth"


def test_the_number_of_clusters_reaches_the_computation() -> None:
    assert len(clusters(xv.trajectory_clusters(PANEL, "growth", k=4))) == 4
    assert len(clusters(xv.trajectory_clusters(PANEL, "growth", k=2))) == 2


def test_the_french_version_names_the_panels_in_french() -> None:
    fig = xv.trajectory_clusters(PANEL, "growth", lang="fr")
    assert clusters(fig)[0].get_title().startswith("Groupe 1 :")
    assert fig._suptitle.get_text().startswith("Types de trajectoires de growth")
    assert xv.trajectory_clusters(PANEL, "growth", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of clusters from 2 to 8"):
        xv.trajectory_clusters(PANEL, "growth", k=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.trajectory_clusters(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.trajectory_clusters(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
