"""The computation behind ``small_multiples``: the order of the panels, the mean and the lines."""

from __future__ import annotations

import numpy as np
import pytest

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.small_multiples import DEFAULT_SAMPLE

PANEL = synthetic_panel(40, 10, drop=0.1, seed=4)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.small_multiples(PANEL, "growth").variable == "growth"
    assert "small_multiples" in data.computation_names()


def test_a_sample_of_sixteen_is_drawn_by_default_in_the_order_of_the_panel() -> None:
    result = data.small_multiples(PANEL, "growth")
    labels = [line.label for line in result.lines]
    assert DEFAULT_SAMPLE == 16 and len(labels) == 16 and labels == sorted(labels)
    assert result.selection.n_total == 40


def test_by_mean_the_highest_unit_comes_first() -> None:
    result = data.small_multiples(PANEL, "growth", sort="mean")
    means = PANEL.frame.groupby("country")["growth"].mean()
    drawn = [means[line.label] for line in result.lines]
    assert drawn == sorted(drawn, reverse=True)
    assert {line.label for line in result.lines} == {
        line.label for line in data.small_multiples(PANEL, "growth").lines
    }  # the same units, another order


def test_the_mean_of_each_period_is_over_all_the_units_not_the_ones_drawn() -> None:
    result = data.small_multiples(PANEL, "growth", sample=3)
    expected = PANEL.frame.groupby("year")["growth"].mean()
    np.testing.assert_allclose(result.mean_values, expected.to_numpy())
    assert result.mean_positions.tolist() == list(range(10)) and len(result.lines) == 3


def test_the_trajectories_are_the_observed_values_of_each_unit() -> None:
    result = data.small_multiples(PANEL, "growth", units=["C02", "C05"])
    for line in result.lines:
        own = PANEL.frame[PANEL.frame["country"] == line.label].sort_values("year")
        np.testing.assert_allclose(line.values, own["growth"].to_numpy())


def test_the_time_window_and_the_units_come_from_the_usual_options() -> None:
    result = data.small_multiples(PANEL, "growth", time=(2002, 2004), sample=4, highlight=["C07"])
    assert result.mean_positions.tolist() == [2, 3, 4]
    assert "C07" in [line.label for line in result.lines]
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.small_multiples(PANEL, "growth", time=(2090, 2095))


def test_an_unknown_order_is_refused_and_named() -> None:
    with pytest.raises(VizError, match="sort must be 'unit' or 'mean', got 'name'"):
        data.small_multiples(PANEL, "growth", sort="name")  # type: ignore[arg-type]


def test_the_table_and_the_frozen_result() -> None:
    result = data.small_multiples(PANEL, "growth", sample=3)
    frame = result.to_frame()
    assert list(frame.columns) == ["unit", "position", "growth"]
    assert set(frame["unit"]) == {line.label for line in result.lines}
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
