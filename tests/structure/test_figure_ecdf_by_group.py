"""The figure ``ecdf_by_group``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("ecdf_by_group")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 2)
    assert spec.gallery[0].kwargs == {"by": "region"}


def test_there_is_a_step_curve_per_group_with_the_computed_points() -> None:
    ax = xv.ecdf_by_group(PANEL, "growth", by="region")
    result = data.ecdf_by_group(PANEL, "growth", by="region")
    assert len(ax.lines) == 3
    for line, x, f in zip(ax.lines, result.x, result.cdf, strict=True):
        np.testing.assert_allclose(line.get_xdata(), x)
        np.testing.assert_allclose(line.get_ydata(), f)
        assert line.get_drawstyle() == "steps-post"
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["Centre", "North", "South"]
    assert ax.get_ylim() == (0, 1.02)


def test_two_groups_write_the_largest_gap_and_its_test() -> None:
    ax = xv.ecdf_by_group(PANEL, "growth", by="year", time=(2000, 2001))
    result = data.ecdf_by_group(PANEL, "growth", by="year", time=(2000, 2001))
    (note,) = [t.get_text() for t in ax.texts]
    assert note.startswith(f"largest gap between the two curves {result.ks_statistic:.2f}")
    assert "Kolmogorov-Smirnov p " in note
    assert not [t for t in xv.ecdf_by_group(PANEL, "growth", by="region").texts]


def test_the_axes_are_named_and_the_legend_can_be_removed() -> None:
    ax = xv.ecdf_by_group(PANEL, "growth", by="region", legend=False)
    assert ax.get_xlabel() == "growth" and ax.get_ylabel() == "Share of values up to x"
    assert ax.get_title() == "growth by region: distribution function"
    assert ax.get_legend() is None


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.ecdf_by_group(PANEL, "growth", by="region", lang="fr")
    assert ax.get_ylabel() == "Part des valeurs jusqu'à x"
    assert ax.get_title() == "growth selon region : fonction de répartition"
    assert xv.ecdf_by_group(PANEL, "growth", by="region", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.ecdf_by_group(PANEL, "growth", by="region", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        xv.ecdf_by_group(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.ecdf_by_group(PANEL, "growth", by="region", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.ecdf_by_group(PANEL, "growth", by="region", theme="slides")
    assert dict(matplotlib.rcParams) == before
