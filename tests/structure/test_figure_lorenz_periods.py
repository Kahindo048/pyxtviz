"""The figure ``lorenz_periods``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("lorenz_periods")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 3)
    assert spec.gallery[0].args == ("output",)


def test_there_is_a_curve_per_period_and_a_dotted_diagonal() -> None:
    ax = xv.lorenz_periods(PANEL, "output")
    result = data.lorenz_periods(PANEL, "output")
    curves = [ln for ln in ax.lines if ln.get_linestyle() == "-"]
    assert len(curves) == 5
    for line, p, share in zip(curves, result.population, result.share, strict=True):
        np.testing.assert_allclose(line.get_xdata(), p)
        np.testing.assert_allclose(line.get_ydata(), share)
    (diagonal,) = [ln for ln in ax.lines if ln.get_linestyle() == ":"]
    assert list(diagonal.get_xdata()) == [0, 1] == list(diagonal.get_ydata())


def test_the_plot_is_a_unit_square() -> None:
    ax = xv.lorenz_periods(PANEL, "output")
    assert ax.get_xlim() == (0, 1) and ax.get_ylim() == (0, 1) and ax.get_box_aspect() == 1.0


def test_each_curve_is_named_with_its_period_and_its_gini() -> None:
    ax = xv.lorenz_periods(PANEL, "output")
    result = data.lorenz_periods(PANEL, "output")
    names = [t.get_text() for t in ax.texts if "Gini" in t.get_text()]
    assert names == [
        f"{2000 + p}: Gini {g:.2f}" for p, g in zip(result.positions, result.gini, strict=True)
    ]
    assert any(
        t.get_text() == "diagonal: perfect equality; 5 of 12 periods drawn" for t in ax.texts
    )


def test_the_axes_are_named() -> None:
    ax = xv.lorenz_periods(PANEL, "output")
    assert ax.get_xlabel() == "Share of the units, from the smallest"
    assert (
        ax.get_ylabel() == "Share of the total"
        and ax.get_title() == "Inequality of output between units"
    )


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.lorenz_periods(PANEL, "output", lang="fr")
    assert ax.get_ylabel() == "Part du total"
    assert ax.get_title() == "Inégalité de output entre les unités"
    assert any(": Gini" in t.get_text() and " : Gini" in t.get_text() for t in ax.texts)
    assert xv.lorenz_periods(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.lorenz_periods(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="negative value"):
        xv.lorenz_periods(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.lorenz_periods(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.lorenz_periods(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before
