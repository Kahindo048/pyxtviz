"""The computation behind ``bubble_periods``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.bubble_periods import MAX_PERIODS, MAX_POINTS, MIN_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.bubble_periods(PANEL, "income", "growth").x_name == "income"
    assert "bubble_periods" in data.computation_names()


def test_six_periods_are_spread_evenly_and_hold_the_values_of_their_units() -> None:
    result = data.bubble_periods(PANEL, "income", "growth", size="wage", color="trade")
    assert result.positions.tolist() == [0, 2, 4, 7, 9, 11] and result.n_periods == 12
    assert (result.size_name, result.color_name) == ("wage", "trade")
    frame = PANEL.frame.dropna(subset=["income", "growth", "wage", "trade"])
    first = frame[frame["year"] == 2000]
    assert result.n_units[0] == len(first)
    np.testing.assert_allclose(np.sort(result.x[0]), np.sort(first["income"].to_numpy()))
    np.testing.assert_allclose(np.sort(result.size[0]), np.sort(first["wage"].to_numpy()))  # type: ignore[index]


def test_the_limits_and_the_ranges_cover_every_bubble_drawn() -> None:
    result = data.bubble_periods(PANEL, "income", "growth", size="wage", color="trade")
    x0, x1, y0, y1 = result.limits
    assert x0 == min(v.min() for v in result.x) and y1 == max(v.max() for v in result.y)
    assert result.size_range == (
        min(v.min() for v in result.size),  # type: ignore[union-attr]
        max(v.max() for v in result.size),  # type: ignore[union-attr]
    )
    assert result.color_range is not None and x1 > x0


def test_without_size_and_colour_there_are_none() -> None:
    result = data.bubble_periods(PANEL, "income", "growth")
    assert result.size is None and result.color is None
    assert result.size_range is None and result.color_range is None
    assert result.to_frame().columns.tolist() == ["position", "x", "y"]
    full = data.bubble_periods(PANEL, "income", "growth", size="wage", color="trade").to_frame()
    assert full.columns.tolist() == ["position", "x", "y", "size", "color"]


def test_a_period_with_many_units_is_sampled_the_same_way_each_time() -> None:
    rng = np.random.default_rng(0)
    n = 2_000
    frame = pd.DataFrame(
        {
            "id": np.tile(np.arange(n), 2),
            "t": np.repeat([1, 2], n),
            "x": rng.normal(size=2 * n),
            "y": rng.normal(size=2 * n),
        }
    )
    panel = xt.xtset(frame, "id", "t")
    first = data.bubble_periods(panel, "x", "y", n_periods=2)
    assert first.x[0].size == MAX_POINTS and first.n_units.tolist() == [n, n]
    np.testing.assert_array_equal(
        first.x[0], data.bubble_periods(panel, "x", "y", n_periods=2).x[0]
    )
    other = data.bubble_periods(panel, "x", "y", n_periods=2, sample_seed=5)
    assert not np.array_equal(first.x[0], other.x[0])


def test_the_number_of_periods_and_the_window_reach_the_selection() -> None:
    assert data.bubble_periods(PANEL, "income", "growth", n_periods=3).positions.size == 3
    narrow = data.bubble_periods(PANEL, "income", "growth", time=(2002, 2004))
    assert narrow.positions.tolist() == [2, 3, 4]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match=rf"give a whole number of periods from 2 to {MAX_PERIODS}"):
        data.bubble_periods(PANEL, "income", "growth", n_periods=1)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes de 2 à 6"):
        data.bubble_periods(PANEL, "income", "growth", n_periods=9, lang="fr")
    few = xt.xtset(pd.DataFrame({"id": [1, 2], "t": 1, "x": [1.0, 2], "y": [1.0, 2]}), "id", "t")
    with pytest.raises(VizError, match=f"no period has {MIN_UNITS} units with x, y all observed"):
        data.bubble_periods(few, "x", "y")
