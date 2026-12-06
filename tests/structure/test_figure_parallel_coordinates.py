"""The figure ``parallel_coordinates``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
VARIABLES = ["growth", "income", "wage", "trade"]


def profiles(ax):  # type: ignore[no-untyped-def]
    return [line for line in ax.lines if len(line.get_xdata()) == len(VARIABLES)]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("parallel_coordinates")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 3)
    assert spec.gallery[0].args == (VARIABLES,) and spec.default_sample == 40


def test_there_is_a_line_per_unit_through_its_standardised_means() -> None:
    ax = xv.parallel_coordinates(PANEL, VARIABLES)
    result = data.parallel_coordinates(PANEL, VARIABLES)
    drawn = profiles(ax)
    assert len(drawn) == result.z.shape[0] == 40
    np.testing.assert_allclose(
        sorted(line.get_ydata()[0] for line in drawn), sorted(result.z[:, 0])
    )
    assert [t.get_text() for t in ax.get_xticklabels()] == VARIABLES


def test_the_highlighted_units_are_in_colour_and_named_at_the_end() -> None:
    ax = xv.parallel_coordinates(PANEL, VARIABLES, highlight=["C03", "C17"])
    result = data.parallel_coordinates(PANEL, VARIABLES, highlight=["C03", "C17"])
    thick = [line for line in profiles(ax) if line.get_marker() == "o"]
    assert len(thick) == 2
    names = [t.get_text() for t in ax.texts]
    assert sorted(names) == ["C03", "C17"]
    row = result.labels.tolist().index("C03")
    match = [line for line in thick if np.allclose(line.get_ydata(), result.z[row])]
    assert len(match) == 1


def test_a_line_marks_the_average_and_the_sample_is_announced() -> None:
    ax = xv.parallel_coordinates(PANEL, VARIABLES)
    assert any(
        line.get_linestyle() == ":" and list(line.get_ydata()) == [0, 0] for line in ax.lines
    )
    assert ax.get_title(loc="right") == "40 of 60 units (seed 0)"
    assert ax.get_title() == "Profile of the units over 4 variables"
    assert ax.get_ylabel() == "Mean of the unit, in standard deviations"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.parallel_coordinates(PANEL, VARIABLES, lang="fr")
    assert ax.get_ylabel() == "Moyenne de l'unité, en écarts-types"
    assert ax.get_title() == "Profil des unités sur 4 variables"
    assert xv.parallel_coordinates(PANEL, VARIABLES, title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.parallel_coordinates(PANEL, VARIABLES, ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give at least two variables"):
        xv.parallel_coordinates(PANEL, ["growth"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.parallel_coordinates(PANEL, VARIABLES, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.parallel_coordinates(PANEL, VARIABLES, theme="slides")
    assert dict(matplotlib.rcParams) == before
