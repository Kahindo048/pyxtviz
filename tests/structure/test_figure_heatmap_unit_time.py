"""The figure ``heatmap_unit_time``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(25, 8, drop=0.15, seed=3)


def image_of(ax: Axes) -> np.ndarray:
    (image,) = ax.images
    return np.ma.filled(image.get_array(), np.nan)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("heatmap_unit_time")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 1)
    assert "heatmap_unit_time" in xv.list_kinds("dynamics") and spec.gallery


def test_the_cells_are_the_grid_computed_with_missing_cells_masked() -> None:
    ax = xv.heatmap_unit_time(PANEL, "growth")
    result = xv.data.heatmap_unit_time(PANEL, "growth")
    np.testing.assert_allclose(image_of(ax), result.grid, equal_nan=True)
    (image,) = ax.images
    assert np.ma.getmaskarray(image.get_array()).sum() == int(np.isnan(result.grid).sum())
    assert matplotlib.colors.to_hex(image.cmap(np.ma.masked)) == get_theme("paper").grid


def test_the_rows_are_the_units_named_when_they_are_few() -> None:
    ax = xv.heatmap_unit_time(PANEL, "growth")
    result = xv.data.heatmap_unit_time(PANEL, "growth")
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()
    assert ax.get_ylabel() == "Units, the highest mean first"
    assert xv.heatmap_unit_time(PANEL, "growth", sort="unit").get_ylabel() == "Units"
    many = xv.heatmap_unit_time(synthetic_panel(60, 4, seed=3), "growth")
    assert list(many.get_yticks()) == []  # too many to name


def test_the_columns_are_the_periods_on_the_calendar_labels() -> None:
    ax = xv.heatmap_unit_time(PANEL, "growth")
    assert [t.get_text() for t in ax.get_xticklabels()][0] == "2000"
    assert ax.get_xlabel() == "year"


def test_a_colour_bar_names_the_variable_and_the_default_scale_is_viridis() -> None:
    ax = xv.heatmap_unit_time(PANEL, "growth")
    assert ax.figure.axes[-1].get_ylabel() == "growth"
    assert ax.images[0].cmap.name == "viridis"
    assert xv.heatmap_unit_time(PANEL, "growth", palette="cividis").images[0].cmap.name == "cividis"


def test_a_very_tall_map_is_summarised_and_says_so() -> None:
    ax = xv.heatmap_unit_time(synthetic_panel(2_500, 4, seed=3), "growth")
    assert image_of(ax).shape[0] == 834  # blocks of 3 units: 2 500 / 3, rounded up
    assert any("each row is the mean of 3 neighbouring units" in t.get_text() for t in ax.texts)
    assert ax.get_ylim() == pytest.approx((2_499.5, -0.5))  # the axis is still in units
    assert not xv.heatmap_unit_time(PANEL, "growth").texts


def test_the_title_the_french_version_and_the_time_window() -> None:
    assert xv.heatmap_unit_time(PANEL, "growth").get_title() == "growth: every unit, every period"
    fr = xv.heatmap_unit_time(PANEL, "growth", lang="fr")
    assert fr.get_title() == "growth : chaque unité, chaque période"
    assert fr.get_ylabel() == "Unités, la moyenne la plus haute d'abord"
    assert image_of(xv.heatmap_unit_time(PANEL, "growth", time=(2002, 2004))).shape[1] == 3
    assert xv.heatmap_unit_time(PANEL, "growth", title="").get_title() == ""


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.heatmap_unit_time(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be 'mean' or 'unit'"):
        xv.heatmap_unit_time(PANEL, "growth", sort="name")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.heatmap_unit_time(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.heatmap_unit_time(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
