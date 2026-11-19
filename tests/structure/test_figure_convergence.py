"""The figure ``convergence``: what is drawn, compared with the computation."""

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


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("convergence")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 3)
    assert spec.gallery[0].args == ("output",)


def test_there_is_a_point_per_unit_and_the_line_has_the_slope_of_the_fit() -> None:
    ax = xv.convergence(PANEL, "output")
    result = data.convergence(PANEL, "output")
    (cloud,) = ax.collections
    np.testing.assert_allclose(
        np.asarray(cloud.get_offsets()), np.c_[result.initial, result.growth]
    )
    (line,) = [ln for ln in ax.lines if len(ln.get_xdata()) == 2 and ln.get_linewidth() > 1.2]
    x0, x1 = line.get_xdata()
    y0, y1 = line.get_ydata()
    assert (y1 - y0) / (x1 - x0) == pytest.approx(result.beta)


def test_the_axes_and_the_note_are_named() -> None:
    ax = xv.convergence(PANEL, "output")
    result = data.convergence(PANEL, "output")
    assert ax.get_xlabel() == "Initial level of output (log)"
    assert ax.get_ylabel() == "Average growth per period"
    assert [t.get_text() for t in ax.texts] == [
        f"slope {result.beta:.3g} (standard error {result.std_error:.2g}), "
        f"R² {result.r_squared:.2f}; 60 of 60 units"
    ]


def test_the_title_gives_the_verdict() -> None:
    assert xv.convergence(PANEL, "output").get_title() == "output: convergence?"
    assert xv.convergence(PANEL, "output", lang="fr").get_title() == "output : convergence ?"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.convergence(PANEL, "output", lang="fr")
    assert ax.get_ylabel() == "Croissance moyenne par période"
    assert "unités sur 60" in ax.texts[0].get_text()
    assert xv.convergence(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.convergence(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="that are not positive"):
        xv.convergence(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.convergence(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.convergence(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before
