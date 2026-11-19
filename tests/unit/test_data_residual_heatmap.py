"""The computation behind ``residual_heatmap``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Three units over four periods; c is not observed in the first one."""
    values = {"a": [1.0, -1.0, 1.0, -1.0], "b": [2.0, 0.0, -2.0, 0.0], "c": [None, 4.0, -4.0, 0.0]}
    rows = [(u, t + 1, v) for u, vs in values.items() for t, v in enumerate(vs) if v is not None]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "e"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.residual_heatmap(PANEL, "growth").variable == "growth"
    assert "residual_heatmap" in data.computation_names()


def test_the_matrix_is_written_by_hand_in_raw_values() -> None:
    result = data.residual_heatmap(hand_panel(), "e", standardize=False, threshold=3)
    assert result.labels.tolist() == ["c", "b", "a"]  # the largest absolute residual first
    assert result.positions.tolist() == [0, 1, 2, 3] and result.scale == 1.0
    np.testing.assert_allclose(
        result.grid,
        [[np.nan, 4.0, -4.0, 0.0], [2.0, 0.0, -2.0, 0.0], [1.0, -1.0, 1.0, -1.0]],
    )
    assert (result.n_large, result.n_cells, result.n_units_large) == (2, 11, 1)
    assert result.to_frame().index.tolist() == ["c", "b", "a"]


def test_standardising_divides_by_the_spread_of_all_the_residuals() -> None:
    result = data.residual_heatmap(hand_panel(), "e", threshold=1.5)
    sd = float(np.std([1, -1, 1, -1, 2, 0, -2, 0, 4, -4, 0]))
    assert result.scale == pytest.approx(sd)
    np.testing.assert_allclose(result.grid[0, 1:], np.array([4.0, -4.0, 0.0]) / sd)
    assert result.n_large == int(
        (np.abs(np.array([4.0, -4.0, 2.0, -2.0, 1, -1, 1, -1]) / sd) > 1.5).sum()
    )


def test_within_removes_the_mean_of_each_unit_and_the_order_can_be_the_panels() -> None:
    frame = hand_panel().frame.copy()
    frame["e"] = frame["e"] + 10.0
    shifted = xt.xtset(frame, "id", "t")
    centred = data.residual_heatmap(shifted, "e", within=True, standardize=False, sort="unit")
    assert centred.within and centred.labels.tolist() == ["a", "b", "c"]
    np.testing.assert_allclose(centred.grid[0], [1.0, -1.0, 1.0, -1.0])  # a: mean 0 already
    np.testing.assert_allclose(centred.grid[2, 1:], np.array([4.0, -4.0, 0.0]) - 0.0)
    raw = data.residual_heatmap(shifted, "e", standardize=False, sort="unit")
    assert raw.grid[0, 0] == 11.0


def test_the_cells_are_those_of_pandas_and_a_time_window_keeps_some_periods() -> None:
    result = data.residual_heatmap(PANEL, "growth", standardize=False, sort="unit")
    wide = PANEL.frame.pivot(index="country", columns="year", values="growth")
    np.testing.assert_allclose(result.grid, wide.to_numpy())
    assert result.labels.tolist() == wide.index.tolist()
    part = data.residual_heatmap(PANEL, "growth", time=(2003, 2005))
    assert part.positions.tolist() == [3, 4, 5] and part.grid.shape[1] == 3


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be"):
        data.residual_heatmap(PANEL, "growth", sort="mean")
    with pytest.raises(VizError, match="sort doit"):
        data.residual_heatmap(PANEL, "growth", sort="mean", lang="fr")
    with pytest.raises(VizError, match="threshold must be"):
        data.residual_heatmap(PANEL, "growth", threshold=0)
    flat = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "e": [1.0, 1.0, 1.0, 1.0]})
    with pytest.raises(VizError, match="no spread"):
        data.residual_heatmap(xt.xtset(flat, "id", "t"), "e")
