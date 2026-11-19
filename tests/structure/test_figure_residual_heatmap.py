"""The figure ``residual_heatmap``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("residual_heatmap")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 3)
    assert spec.gallery[0].kwargs == {"within": True}


def test_the_image_is_the_matrix_of_the_computation_on_a_scale_centred_on_zero() -> None:
    ax = xv.residual_heatmap(PANEL, "growth")
    result = data.residual_heatmap(PANEL, "growth")
    (image,) = ax.images
    shown = np.ma.filled(image.get_array().astype(float), np.nan)
    np.testing.assert_allclose(shown, result.grid)
    low, high = image.get_clim()
    assert low == -high and high >= 3.0
    assert ax.get_xlabel() == "year" and ax.get_ylabel() == "Units, the largest residual first"


def test_the_colour_bar_is_in_standard_deviations_unless_the_values_are_raw() -> None:
    ax = xv.residual_heatmap(PANEL, "growth")
    assert ax.figure.axes[-1].get_ylabel() == "growth (standard deviations)"
    raw = xv.residual_heatmap(PANEL, "growth", standardize=False)
    assert raw.figure.axes[-1].get_ylabel() == "growth"


def test_the_note_counts_the_large_residuals_and_the_title_names_the_column() -> None:
    ax = xv.residual_heatmap(PANEL, "growth", threshold=2.0)
    result = data.residual_heatmap(PANEL, "growth", threshold=2.0)
    note = (
        f"{result.n_large} of {result.n_cells} residuals beyond 2 standard deviations, "
        f"in {result.n_units_large} units"
    )
    assert note in [t.get_text() for t in ax.texts]
    assert ax.get_title() == "Residuals growth: every unit, every period"
    raw = xv.residual_heatmap(PANEL, "growth", standardize=False, threshold=2.0)
    assert any("in absolute value" in t.get_text() for t in raw.texts)


def test_the_units_are_named_when_there_are_few_of_them() -> None:
    few = xv.residual_heatmap(PANEL, "growth", sort="unit", time=(2000, 2011))
    assert few.get_yticklabels() == []  # 60 units: too many to name
    small = synthetic_panel(12, 6, drop=0.0, seed=3)
    ax = xv.residual_heatmap(small, "growth", sort="unit")
    assert [t.get_text() for t in ax.get_yticklabels()] == [f"C{i:02d}" for i in range(1, 13)]
    assert ax.get_ylabel() == "Units"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.residual_heatmap(PANEL, "growth", lang="fr")
    assert ax.get_title() == "Résidus growth : chaque unité, chaque période"
    assert ax.figure.axes[-1].get_ylabel() == "growth (écarts types)"
    assert any("écarts types, dans" in t.get_text() for t in ax.texts)
    assert xv.residual_heatmap(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.residual_heatmap(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be"):
        xv.residual_heatmap(PANEL, "growth", sort="mean")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.residual_heatmap(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.residual_heatmap(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
