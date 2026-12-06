"""The computation behind ``event_heatmap``: by hand, and against pandas."""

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
    """Four units, 5 periods: a adopts in period 2, b in period 3, c in period 4, d never."""
    rows = []
    adopts = {"a": 2, "b": 3, "c": 4, "d": None}
    for unit, when in adopts.items():
        for t in (1, 2, 3, 4, 5):
            treated = 0 if when is None else int(t >= when)
            rows.append((unit, t, treated, 10.0 * "abcd".index(unit) + t * t))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.event_heatmap(PANEL, "growth", indicator="reform").variable == "growth"
    assert "event_heatmap" in data.computation_names()


def test_the_map_is_written_by_hand_in_steps_from_the_event() -> None:
    result = data.event_heatmap(hand_panel(), "x", indicator="d", window=(-1, 1))
    assert result.labels.tolist() == ["a", "b", "c"] and result.n_never == 1
    assert result.steps.tolist() == [-1, 0, 1] and result.event_position.tolist() == [1, 2, 3]
    # x = 10 * unit + t^2 ; a: t = 1, 2, 3 -> 1, 4, 9 ; b: t = 2, 3, 4 ; c: t = 3, 4, 5
    expected = [[1.0, 4.0, 9.0], [14.0, 19.0, 26.0], [29.0, 36.0, 45.0]]
    np.testing.assert_allclose(result.grid, expected)
    assert result.n_units == 3 and result.sort == "event"


def test_the_window_cuts_the_steps_and_leaves_holes_where_a_unit_is_not_observed() -> None:
    result = data.event_heatmap(hand_panel(), "x", indicator="d", window=(-3, 3))
    assert result.steps.tolist() == [-3, -2, -1, 0, 1, 2, 3]
    assert np.isnan(result.grid[0, :2]).all() and np.isfinite(result.grid[0, 2:]).all()  # a
    assert np.isfinite(result.grid[2, :5]).all() and np.isnan(result.grid[2, 5:]).all()  # c


def test_rebasing_shifts_each_unit_by_its_mean_before_the_event() -> None:
    result = data.event_heatmap(hand_panel(), "x", indicator="d", window=(-1, 1), rebase=True)
    # a has one period before its event (1): shifted by 1 ; b by 4 ; c by 9
    assert result.labels.tolist() == ["a", "b", "c"] and result.rebase
    np.testing.assert_allclose(result.grid[:, 0], 0.0)
    np.testing.assert_allclose(result.grid[:, 1], [3.0, 5.0, 7.0])


def test_a_unit_with_nothing_before_its_event_is_left_out_of_a_rebased_map() -> None:
    frame = hand_panel().frame.copy()
    first = (frame["id"] == "a") & (frame["t"] == 1)
    result = data.event_heatmap(
        xt.xtset(frame[~first], "id", "t"), "x", indicator="d", window=(-1, 1), rebase=True
    )
    assert result.labels.tolist() == ["b", "c"] and result.n_dropped == 1


def test_the_rows_can_be_sorted_by_event_by_mean_or_by_unit() -> None:
    by_mean = data.event_heatmap(hand_panel(), "x", indicator="d", window=(-1, 1), sort="mean")
    assert by_mean.labels.tolist() == ["c", "b", "a"]
    by_unit = data.event_heatmap(hand_panel(), "x", indicator="d", window=(-1, 1), sort="unit")
    assert by_unit.labels.tolist() == ["a", "b", "c"]
    frame = data.event_heatmap(PANEL, "growth", indicator="reform").to_frame()
    assert frame.index.name == "unit" and frame.columns[0] == -5


def test_the_cells_are_those_of_pandas() -> None:
    result = data.event_heatmap(PANEL, "growth", indicator="reform", window=(-2, 2))
    frame = PANEL.frame
    first = frame[frame["reform"] > 0].groupby("country")["year"].min()
    start = int(frame["year"].min())
    for row, unit in enumerate(result.labels[:5]):
        mine = frame[frame["country"] == unit].set_index("year")["growth"]
        for column, step in enumerate(result.steps):
            year = int(first[unit] + step)
            want = mine.get(year, np.nan)
            got = result.grid[row, column]
            assert (np.isnan(got) and np.isnan(want)) or got == pytest.approx(want)
    assert result.event_position[0] == first.min() - start


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be"):
        data.event_heatmap(PANEL, "growth", indicator="reform", sort="size")
    with pytest.raises(VizError, match="doit valoir"):
        data.event_heatmap(PANEL, "growth", indicator="reform", sort="size", lang="fr")
    with pytest.raises(VizError, match="window must be"):
        data.event_heatmap(PANEL, "growth", indicator="reform", window=(2, 5))
    with pytest.raises(VizError, match="rebase=True needs"):
        data.event_heatmap(PANEL, "growth", indicator="reform", window=(0, 3), rebase=True)
    with pytest.raises(VizError, match="exactly one"):
        data.event_heatmap(PANEL, "growth")
