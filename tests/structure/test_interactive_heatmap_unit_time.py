"""The interactive figure ``heatmap_unit_time``: the map, compared with the computation (M.2.1)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.interactive.dynamics import heatmap_unit_time as module  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.15)


def test_the_cells_are_the_computed_grid_with_the_holes_left_empty() -> None:
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth")
    data = xv.data.heatmap_unit_time(PANEL, "growth")
    z = np.asarray(fig.data[0].z, dtype=float)
    assert z.shape == data.grid.shape
    np.testing.assert_allclose(z, data.grid, equal_nan=True)
    assert np.isnan(z).any(), "the panel has holes"
    assert fig.data[0].hoverongaps is False


def test_the_rows_are_the_units_in_the_order_of_the_computation_and_the_first_is_at_the_top() -> (
    None
):
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth")
    data = xv.data.heatmap_unit_time(PANEL, "growth")
    assert list(fig.data[0].y) == [str(unit) for unit in data.labels]
    assert fig.layout.yaxis.autorange == "reversed"
    by_unit = xv.interactive.heatmap_unit_time(PANEL, "growth", sort="unit")
    assert list(by_unit.data[0].y) == sorted(by_unit.data[0].y)


def test_the_columns_are_the_periods_of_the_calendar() -> None:
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth", time=(2002, 2005))
    assert list(fig.data[0].x) == ["2002", "2003", "2004", "2005"]
    assert fig.layout.xaxis.title.text == "year"


def test_it_has_the_labels_and_the_title_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth")
    ax = xv.heatmap_unit_time(PANEL, "growth")
    assert fig.layout.title.text == ax.get_title() == "growth: every unit, every period"
    assert fig.layout.yaxis.title.text == ax.get_ylabel()
    assert fig.data[0].colorbar.title.text == "growth"
    assert xv.interactive.heatmap_unit_time(PANEL, "growth", title="").layout.title.text in (
        "",
        None,
    )


def test_the_cells_that_are_not_observed_show_the_grey_of_the_theme() -> None:
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth")
    assert fig.layout.plot_bgcolor == get_theme("paper").grid


def test_a_sequential_palette_gives_the_scale_and_a_categorical_one_is_ignored() -> None:
    cividis = xv.interactive.heatmap_unit_time(PANEL, "growth", palette="cividis")
    default = xv.interactive.heatmap_unit_time(PANEL, "growth")
    assert cividis.data[0].colorscale != default.data[0].colorscale
    ignored = xv.interactive.heatmap_unit_time(PANEL, "growth", palette="okabe_ito")
    assert ignored.data[0].colorscale == default.data[0].colorscale


def test_each_cell_names_its_unit_and_period_and_gives_its_value() -> None:
    template = xv.interactive.heatmap_unit_time(PANEL, "growth").data[0].hovertemplate
    assert "%{y}" in template and "%{x}" in template and "growth = %{z" in template


def test_the_names_of_the_units_are_shown_up_to_forty_and_not_beyond() -> None:
    assert xv.interactive.heatmap_unit_time(PANEL, "growth").layout.yaxis.showticklabels is True
    many = synthetic_panel(45, 6)
    assert xv.interactive.heatmap_unit_time(many, "growth").layout.yaxis.showticklabels is False


def test_a_grid_taller_than_the_limit_is_summarised_in_blocks_and_says_so(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, "MAX_ROWS", 10)
    fig = xv.interactive.heatmap_unit_time(PANEL, "growth")
    assert np.asarray(fig.data[0].z).shape[0] == 10
    assert any("mean of 3 neighbouring units" in a.text for a in fig.layout.annotations)
    assert all("…" in row for row in fig.data[0].y)
    assert np.asarray(fig.data[0].z).shape[0] < 30


def test_a_sort_that_is_not_one_is_refused_as_in_the_matplotlib_figure() -> None:
    with pytest.raises(VizError) as interactive:
        xv.interactive.heatmap_unit_time(PANEL, "growth", sort="alphabet")
    with pytest.raises(VizError) as plain:
        xv.heatmap_unit_time(PANEL, "growth", sort="alphabet")
    assert str(interactive.value) == str(plain.value)
