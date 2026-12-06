"""The figure ``coverage_by_group``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(30, 12, drop=0.15, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("coverage_by_group")
    assert (spec.family, spec.level, spec.wave) == ("structure", "axes", 2)
    assert "coverage_by_group" in xv.list_kinds("structure") and spec.gallery


def test_there_is_a_line_per_group_with_the_units_observed_and_a_dotted_line_at_its_size() -> None:
    ax = xv.coverage_by_group(PANEL, by="region")
    result = data.coverage_by_group(PANEL, by="region")
    solid = [line for line in ax.lines if line.get_linestyle() == "-"]
    dotted = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert len(solid) == len(dotted) == len(result.labels) == 3
    for line, row, top in zip(solid, result.observed, dotted, strict=True):
        np.testing.assert_allclose(line.get_ydata(), row)
        np.testing.assert_allclose(line.get_xdata(), result.positions + 2000)
        assert top.get_ydata()[0] == top.get_ydata()[1] == result.n_units[solid.index(line)]


def test_the_groups_are_named_at_the_end_of_their_line_in_their_colour() -> None:
    ax = xv.coverage_by_group(PANEL, by="region")
    names = {
        t.get_text(): t.get_color()
        for t in ax.texts
        if t.get_text() in {"North", "Centre", "South"}
    }
    assert set(names) == {"Centre", "North", "South"}
    colours = {line.get_color() for line in ax.lines if line.get_linestyle() == "-"}
    assert set(names.values()) == colours


def test_the_axes_are_named_and_start_at_zero() -> None:
    ax = xv.coverage_by_group(PANEL, by="region")
    assert ax.get_ylabel() == "Units observed" and ax.get_xlabel() == "year"
    assert ax.get_ylim()[0] == 0 and ax.get_title() == "Units observed by region"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.coverage_by_group(PANEL, by="region", lang="fr")
    assert (
        ax.get_ylabel() == "Unités observées" and ax.get_title() == "Unités observées selon region"
    )
    assert xv.coverage_by_group(PANEL, by="region", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    from matplotlib.figure import Figure

    mine = Figure().subplots()
    assert xv.coverage_by_group(PANEL, by="region", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        xv.coverage_by_group(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.coverage_by_group(PANEL, by="region", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.coverage_by_group(PANEL, by="region", theme="slides")
    assert dict(matplotlib.rcParams) == before
