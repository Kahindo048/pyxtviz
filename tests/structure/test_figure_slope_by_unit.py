"""The figure ``slope_by_unit``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("slope_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 2)
    assert spec.gallery[0].args == ("income", "growth")


def test_the_bars_are_the_histogram_of_the_slopes() -> None:
    ax = xv.slope_by_unit(PANEL, "income", "growth")
    result = data.slope_by_unit(PANEL, "income", "growth")
    (container,) = [c for c in ax.containers if isinstance(c, BarContainer)]
    assert [int(b.get_height()) for b in container] == result.counts.tolist()
    np.testing.assert_allclose([b.get_x() for b in container], result.edges[:-1])


def test_three_vertical_lines_mark_the_median_the_within_and_the_pooled_slopes() -> None:
    ax = xv.slope_by_unit(PANEL, "income", "growth")
    result = data.slope_by_unit(PANEL, "income", "growth")
    by_style = {line.get_linestyle(): line.get_xdata()[0] for line in ax.lines}
    assert by_style["-"] == pytest.approx(result.median)
    assert by_style["--"] == pytest.approx(result.within)
    assert by_style[":"] == pytest.approx(result.pooled)
    assert ax.get_legend() is None  # the lines are named in the note


def test_the_note_names_the_lines_and_counts_the_units() -> None:
    ax = xv.slope_by_unit(PANEL, "income", "growth")
    result = data.slope_by_unit(PANEL, "income", "growth")
    (note,) = [t.get_text() for t in ax.texts]
    assert note.startswith(f"solid: median {result.median:.3g}; dashed: within {result.within:.3g}")
    assert f"{result.n_units} of 60 units have a slope" in note


def test_the_axes_are_named() -> None:
    ax = xv.slope_by_unit(PANEL, "income", "growth")
    assert ax.get_xlabel() == "Slope of growth on income, by unit" and ax.get_ylabel() == "Units"
    assert ax.get_title() == "growth on income: slope of each unit"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.slope_by_unit(PANEL, "income", "growth", lang="fr")
    assert ax.get_xlabel() == "Pente de growth sur income, par unité"
    assert "trait plein : médiane" in ax.texts[0].get_text()
    assert xv.slope_by_unit(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.slope_by_unit(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.slope_by_unit(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.slope_by_unit(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.slope_by_unit(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
