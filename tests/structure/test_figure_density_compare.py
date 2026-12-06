"""The figure ``density_compare``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 10, drop=0.1, seed=4)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("density_compare")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 3)
    assert spec.gallery[0].kwargs == {"by": "region"}


def test_there_is_a_curve_and_a_dotted_median_per_group() -> None:
    ax = xv.density_compare(PANEL, "growth", by="region")
    result = data.density_compare(PANEL, "growth", by="region")
    curves = [line for line in ax.lines if line.get_linestyle() == "-"]
    medians = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert len(curves) == len(medians) == 3
    for line, row, marker, centre in zip(
        curves, result.density, medians, result.median, strict=True
    ):
        np.testing.assert_allclose(line.get_ydata(), row)
        assert marker.get_xdata()[0] == pytest.approx(centre)
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["Centre", "North", "South"]


def test_two_groups_write_their_overlap_and_more_do_not() -> None:
    two = xv.density_compare(PANEL, "growth", by="year", time=(2000, 2001))
    result = data.density_compare(PANEL, "growth", by="year", time=(2000, 2001))
    assert [t.get_text() for t in two.texts] == [
        f"dotted: medians; overlap of the two densities {100 * result.overlap:.0f} %"
    ]
    assert [t.get_text() for t in xv.density_compare(PANEL, "growth", by="region").texts] == [
        "dotted: medians"
    ]


def test_the_axes_are_named_and_the_legend_can_be_removed() -> None:
    ax = xv.density_compare(PANEL, "growth", by="region", legend=False)
    assert ax.get_xlabel() == "growth" and ax.get_ylabel() == "Density"
    assert ax.get_title() == "growth by region: density" and ax.get_legend() is None
    assert ax.get_ylim()[0] == 0


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.density_compare(PANEL, "growth", by="region", lang="fr")
    assert ax.get_ylabel() == "Densité" and ax.get_title() == "growth selon region : densité"
    assert xv.density_compare(PANEL, "growth", by="region", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.density_compare(PANEL, "growth", by="region", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        xv.density_compare(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.density_compare(PANEL, "growth", by="region", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.density_compare(PANEL, "growth", by="region", theme="slides")
    assert dict(matplotlib.rcParams) == before
