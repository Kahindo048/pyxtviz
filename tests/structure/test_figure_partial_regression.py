"""The figure ``partial_regression``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)
CALL = {"controls": ["wage"]}


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("partial_regression")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 3)
    assert spec.gallery[0].kwargs == CALL


def test_the_points_are_the_residuals_and_the_line_has_the_slope_of_the_regression() -> None:
    ax = xv.partial_regression(PANEL, "income", "growth", **CALL)
    result = data.partial_regression(PANEL, "income", "growth", **CALL)
    (cloud,) = ax.collections
    np.testing.assert_allclose(np.asarray(cloud.get_offsets()), np.c_[result.ex, result.ey])
    solid = [
        line for line in ax.lines if line.get_linestyle() == "-" and line.get_linewidth() > 1.2
    ]
    (line,) = [
        line
        for line in solid
        if len(line.get_xdata()) == 2 and line.get_xdata()[0] != line.get_xdata()[1]
    ]
    x0, x1 = line.get_xdata()
    y0, y1 = line.get_ydata()
    assert (y1 - y0) / (x1 - x0) == pytest.approx(result.slope)
    dotted = [ln for ln in ax.lines if ln.get_linestyle() == ":"]
    assert (dotted[0].get_ydata()[1] - dotted[0].get_ydata()[0]) / (
        dotted[0].get_xdata()[1] - dotted[0].get_xdata()[0]
    ) == pytest.approx(result.raw_slope)


def test_the_axes_say_what_is_held_constant() -> None:
    ax = xv.partial_regression(PANEL, "income", "growth", **CALL)
    assert ax.get_xlabel() == "income given wage, the units"
    assert ax.get_ylabel() == "growth given wage, the units"
    assert xv.partial_regression(PANEL, "income", "growth").get_xlabel() == "income given the units"
    plain = xv.partial_regression(PANEL, "income", "growth", unit_effects=False)
    assert plain.get_xlabel() == "income given nothing"
    assert ax.get_title() == "growth on income, holding the controls"


def test_the_note_gives_the_slope_its_error_and_the_partial_correlation() -> None:
    ax = xv.partial_regression(PANEL, "income", "growth", **CALL)
    result = data.partial_regression(PANEL, "income", "growth", **CALL)
    (note,) = [t.get_text() for t in ax.texts]
    assert note.startswith(f"slope {result.slope:.3g} (standard error {result.std_error:.2g})")
    assert f"partial correlation {result.partial_r:.2f}; {result.n} rows" in note


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.partial_regression(PANEL, "income", "growth", lang="fr", **CALL)
    assert ax.get_xlabel() == "income sachant wage, les unités"
    assert ax.get_title() == "growth selon income, contrôles tenus constants"
    assert xv.partial_regression(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.partial_regression(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.partial_regression(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.partial_regression(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.partial_regression(PANEL, "income", "growth", theme="slides", **CALL)
    assert dict(matplotlib.rcParams) == before
