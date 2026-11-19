"""The figure ``unit_radar``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.patches import Polygon

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
VARIABLES = ["growth", "income", "wage", "trade"]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("unit_radar")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "figure", 3)
    assert spec.default_sample == 4 and spec.gallery[0].kwargs == {"units": ["C03", "C17"]}


def test_the_figure_is_a_polar_plot_with_a_spoke_per_variable() -> None:
    fig = xv.unit_radar(PANEL, VARIABLES)
    (ax,) = fig.axes
    assert ax.name == "polar" and ax.get_ylim() == (0.0, 1.0)
    assert [t.get_text() for t in ax.get_xticklabels()] == VARIABLES


def test_each_unit_is_a_closed_polygon_through_its_scaled_means() -> None:
    fig = xv.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    result = data.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    (ax,) = fig.axes
    rings = [ln for ln in ax.lines if len(ln.get_ydata()) == len(VARIABLES) + 1]
    assert len(rings) == 2
    for ring, row in zip(rings, result.scaled, strict=True):
        np.testing.assert_allclose(ring.get_ydata()[:-1], row)
        assert ring.get_ydata()[0] == ring.get_ydata()[-1]
    assert len([a for a in ax.patches if isinstance(a, Polygon)]) == 2  # the filled polygons


def test_the_key_names_the_units_and_the_note_says_what_zero_and_one_are() -> None:
    fig = xv.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    (ax,) = fig.axes
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["C03", "C17"]
    assert any(
        "0 = the lowest unit of the panel, 1 = the highest" in t.get_text() for t in ax.texts
    )
    assert fig._suptitle.get_text() == "Profile of 2 units over 4 variables"
    assert (
        xv.unit_radar(PANEL, VARIABLES, units=["C03", "C17"], legend=False).axes[0].get_legend()
        is None
    )


def test_the_default_draws_four_units() -> None:
    fig = xv.unit_radar(PANEL, VARIABLES)
    assert len(fig.axes[0].get_legend().get_texts()) == 4


def test_the_french_version_names_the_figure_in_french() -> None:
    fig = xv.unit_radar(PANEL, VARIABLES, units=["C03", "C17"], lang="fr")
    assert fig._suptitle.get_text() == "Profil de 2 unités sur 4 variables"
    assert any("l'unité la plus basse" in t.get_text() for t in fig.axes[0].texts)
    assert xv.unit_radar(PANEL, VARIABLES, title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give between 3 and 12 variables"):
        xv.unit_radar(PANEL, ["growth", "income"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.unit_radar(PANEL, VARIABLES, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.unit_radar(PANEL, VARIABLES, theme="slides")
    assert dict(matplotlib.rcParams) == before
