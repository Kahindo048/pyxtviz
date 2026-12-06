"""The figure ``missing_heatmap``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

NAN = np.nan


def panel_with_holes() -> xt.PanelData:
    rows = [
        (unit, t, NAN if (unit == "B" and t > 1) else float(t), NAN if unit == "A" else 1.0)
        for unit in "ABC"
        for t in range(1, 5)
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


PANEL = panel_with_holes()


def image_of(ax: Axes) -> np.ndarray:
    (image,) = ax.images
    return np.ma.filled(image.get_array(), np.nan)


def test_the_figure_is_declared_in_its_family_with_two_examples_for_the_gallery() -> None:
    spec = xv.kind_info("missing_heatmap")
    assert (spec.family, spec.level, spec.wave) == ("structure", "axes", 1)
    assert "missing_heatmap" in xv.list_kinds("structure")
    assert [g.slug for g in spec.gallery] == ["missing_heatmap", "missing_heatmap_units"]
    assert spec.relies_on == ("missing_report",)


def test_the_cells_are_the_shares_computed_and_the_rows_are_the_variables() -> None:
    ax = xv.missing_heatmap(PANEL, ["x", "y"])
    result = xv.data.missing_heatmap(PANEL, ["x", "y"])
    np.testing.assert_allclose(image_of(ax), result.share)
    assert image_of(ax).shape == (2, 4)
    assert [t.get_text() for t in ax.get_yticklabels()] == ["x (25 %)", "y (33 %)"]
    assert ax.get_xlabel() == "t"


def test_by_unit_the_columns_are_the_units_most_incomplete_first() -> None:
    ax = xv.missing_heatmap(PANEL, ["x", "y"], over="unit")
    assert [t.get_text() for t in ax.get_xticklabels()] == ["A", "B", "C"]  # A: y all missing
    assert ax.get_xlabel() == "Units, the most incomplete first"
    np.testing.assert_allclose(
        image_of(ax), xv.data.missing_heatmap(PANEL, ["x", "y"], over="unit").share
    )


def test_the_colour_goes_from_the_page_to_the_first_colour_and_has_a_key() -> None:
    ax = xv.missing_heatmap(PANEL, ["x", "y"])
    (image,) = ax.images
    theme = get_theme("paper")
    assert matplotlib.colors.to_hex(image.cmap(0.0)) == theme.background
    assert matplotlib.colors.to_hex(image.cmap(1.0)) == theme.colors[0]
    assert (image.get_clim()) == (0.0, 1.0)
    bar = ax.figure.axes[-1]
    assert bar.get_ylabel() == "Missing values (%)"


def test_a_period_without_any_row_is_drawn_in_the_grid_colour_not_as_complete() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 4, 1, 4], "x": [1.0, NAN, 2.0, 3.0]})
    ax = xv.missing_heatmap(xt.xtset(frame, "id", "t"), ["x"])
    (image,) = ax.images
    assert np.ma.getmaskarray(image.get_array())[0, 1:3].all()
    assert matplotlib.colors.to_hex(image.cmap(np.ma.masked)) == get_theme("paper").grid


def test_the_title_says_the_overall_share_or_that_nothing_is_missing() -> None:
    assert xv.missing_heatmap(PANEL, ["x", "y"]).get_title() == (
        "Missing values: 29.2 % of the cells of 2 variables"
    )
    complete = xv.missing_heatmap(synthetic_panel(5, 4), ["growth", "income"])
    assert complete.get_title() == "No value is missing in these 2 variables"
    assert xv.missing_heatmap(PANEL, ["x"], title="Mine").get_title() == "Mine"


def test_the_french_version_is_in_french() -> None:
    ax = xv.missing_heatmap(PANEL, ["x", "y"], lang="fr")
    assert ax.get_title() == "Valeurs manquantes : 29,2 % des cellules de 2 variables"
    assert ax.figure.axes[-1].get_ylabel() == "Valeurs manquantes (%)"


def test_a_very_wide_map_is_summarised_in_blocks_and_says_so() -> None:
    panel = synthetic_panel(2_500, 3, drop=0.1, seed=3)
    ax = xv.missing_heatmap(panel, ["growth"], over="unit")
    assert image_of(ax).shape[1] == 834  # blocks of 3 units: 2 500 / 3, rounded up
    assert any("each column is the mean of 3 units" in t.get_text() for t in ax.texts)
    assert ax.get_xlim() == pytest.approx((-0.5, 2_499.5))  # the axis is still in units
    assert not xv.missing_heatmap(PANEL, ["x"]).texts


def test_a_figure_with_many_variables_is_taller_and_its_names_are_small() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2]})
    for i in range(20):
        frame[f"v{i:02d}"] = [1.0, NAN, 2.0, 3.0]
    panel = xt.xtset(frame, "id", "t")
    few = xv.missing_heatmap(PANEL, ["x", "y"])
    many = xv.missing_heatmap(panel)
    assert many.figure.get_size_inches()[1] > few.figure.get_size_inches()[1]
    assert many.get_yticklabels()[0].get_fontsize() < few.get_yticklabels()[0].get_fontsize()


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.missing_heatmap(PANEL, ["x", "y"], ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_time_window_restricts_the_columns() -> None:
    ax = xv.missing_heatmap(PANEL, ["x"], time=(2, 3))
    assert image_of(ax).shape == (1, 2)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="over must be 'period' or 'unit'"):
        xv.missing_heatmap(PANEL, ["x"], over="year")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.missing_heatmap(PANEL, ["x"], colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.missing_heatmap(PANEL, ["x", "y"], theme="slides")
    assert dict(matplotlib.rcParams) == before
