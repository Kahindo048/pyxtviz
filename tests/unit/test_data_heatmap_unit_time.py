"""The computation behind ``heatmap_unit_time``: the grid against a pivot of the frame."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """A: 1, 2, 3; B: 10, missing, 30; C only in period 2; E only in period 3, without a value."""
    rows = [
        ("A", 1, 1.0),
        ("A", 2, 2.0),
        ("A", 3, 3.0),
        ("B", 1, 10.0),
        ("B", 2, NAN),
        ("B", 3, 30.0),
        ("C", 2, 5.0),
        ("E", 3, NAN),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.heatmap_unit_time(hand_panel(), "x").variable == "x"
    assert "heatmap_unit_time" in data.computation_names()


def test_the_grid_is_written_by_hand_with_the_highest_mean_first() -> None:
    result = data.heatmap_unit_time(hand_panel(), "x")
    # means: B 20, C 5, A 2, E has no value and goes last
    assert result.labels.tolist() == ["B", "C", "A", "E"]
    expected = np.array([[10.0, NAN, 30.0], [NAN, 5.0, NAN], [1.0, 2.0, 3.0], [NAN, NAN, NAN]])
    np.testing.assert_array_equal(result.grid, expected)
    assert result.positions.tolist() == [0, 1, 2] and result.n_units == 4
    assert result.share_observed == pytest.approx(6 / 12)


def test_in_the_order_of_the_panel_the_rows_keep_their_place() -> None:
    result = data.heatmap_unit_time(hand_panel(), "x", sort="unit")
    assert result.labels.tolist() == ["A", "B", "C", "E"]
    np.testing.assert_array_equal(result.grid[0], [1.0, 2.0, 3.0])


def test_the_grid_is_the_pivot_of_the_frame() -> None:
    panel = synthetic_panel(25, 8, drop=0.15, seed=3)
    result = data.heatmap_unit_time(panel, "growth", sort="unit")
    pivot = panel.frame.pivot(index="country", columns="year", values="growth")
    np.testing.assert_allclose(result.grid, pivot.to_numpy(), equal_nan=True)
    assert result.labels.tolist() == pivot.index.tolist()


def test_the_time_window_restricts_the_columns_and_drops_the_units_without_a_row() -> None:
    result = data.heatmap_unit_time(hand_panel(), "x", time=(2, 2), sort="unit")
    assert result.positions.tolist() == [1] and result.labels.tolist() == ["A", "B", "C"]
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.heatmap_unit_time(hand_panel(), "x", time=(2090, 2095))


def test_an_unknown_order_is_refused_and_named() -> None:
    with pytest.raises(VizError, match="sort must be 'mean' or 'unit', got 'name'"):
        data.heatmap_unit_time(hand_panel(), "x", sort="name")  # type: ignore[arg-type]


def test_the_table_and_the_frozen_result() -> None:
    result = data.heatmap_unit_time(hand_panel(), "x")
    frame = result.to_frame()
    assert frame.index.name == "unit" and frame.shape == (4, 3)
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
