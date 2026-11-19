"""The computation behind the figure ``lines``, compared with what pandas says (D.1.3)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.lines import DEFAULT_SAMPLE, LinesData, UnitLine, period_mean

PANEL = unbalanced_panel()


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.lines is data.dynamics.lines.lines
    assert "lines" in data.computation_names() and "lines" in dir(data)
    with pytest.raises(AttributeError):
        data.not_a_figure  # noqa: B018


def test_the_mean_by_period_is_the_mean_that_pandas_computes() -> None:
    result = data.lines(PANEL, "x")
    expected = PANEL.frame.groupby("t")["x"].mean()
    np.testing.assert_allclose(result.mean_values, expected.to_numpy())
    assert result.mean_positions.tolist() == list(range(10))  # 2000 is position 0


def test_each_line_holds_the_observations_of_its_unit() -> None:
    result = data.lines(PANEL, "x", sample=14)
    frame = PANEL.frame.sort_values(["id", "t"])
    assert [line.label for line in result.lines] == list(range(1, 15))
    for line in result.lines:
        theirs = frame[frame["id"] == line.label]
        np.testing.assert_array_equal(line.values, theirs["x"].to_numpy())
        np.testing.assert_array_equal(line.positions, (theirs["t"] - 2000).to_numpy())


def test_the_default_sample_is_twelve_and_is_the_sample_of_pyxtpanel() -> None:
    assert DEFAULT_SAMPLE == 12
    result = data.lines(PANEL, "x", seed=3)
    assert len(result.lines) == 12 and result.selection.strategy == "random"
    chosen = np.random.default_rng(3).choice(14, size=12, replace=False)
    assert [line.code for line in result.lines] == sorted(int(c) for c in chosen)


def test_the_sample_is_reproducible_and_depends_on_the_seed() -> None:
    first = [line.code for line in data.lines(PANEL, "x", sample=5, seed=11).lines]
    assert first == [line.code for line in data.lines(PANEL, "x", sample=5, seed=11).lines]
    assert first != [line.code for line in data.lines(PANEL, "x", sample=5, seed=12).lines]


def test_the_mean_uses_all_the_units_not_only_those_drawn() -> None:
    few, many = data.lines(PANEL, "x", sample=2), data.lines(PANEL, "x", sample=14)
    np.testing.assert_array_equal(few.mean_values, many.mean_values)


def test_a_calendar_gap_breaks_the_line_with_a_nan() -> None:
    frame = pd.DataFrame({"id": [1, 1, 1, 1], "t": [1, 2, 4, 5], "x": [1.0, 2, 3, 4]})
    (line,) = data.lines(xt.xtset(frame, "id", "t"), "x").lines
    positions, values = line.broken()
    assert positions.tolist() == [0, 1, 1, 3, 4]
    assert np.isnan(values).tolist() == [False, False, True, False, False]
    assert line.values.tolist() == [1, 2, 3, 4]  # the stored values are not changed


def test_a_line_without_a_gap_is_returned_as_it_is() -> None:
    line = UnitLine("a", 0, np.array([0, 1, 2]), np.array([1.0, 2.0, 3.0]))
    assert line.broken()[0] is line.positions and line.broken()[1] is line.values


def test_the_time_window_keeps_only_those_periods_in_the_lines_and_the_mean() -> None:
    result = data.lines(PANEL, "x", sample=14, time=(2003, 2005))
    assert result.mean_positions.tolist() == [3, 4, 5]
    assert all(set(line.positions.tolist()) <= {3, 4, 5} for line in result.lines)
    inside = PANEL.frame[PANEL.frame["t"].between(2003, 2005)]
    np.testing.assert_allclose(result.mean_values, inside.groupby("t")["x"].mean().to_numpy())
    assert result.window.is_restricted


def test_a_term_is_drawn_under_its_canonical_name() -> None:
    result = data.lines(PANEL, "D.x", sample=14)
    assert result.variable == "D.x"
    first = result.lines[0]
    assert np.isnan(first.values[0])  # the first difference of a first observation is missing


def test_highlighted_units_are_kept_even_when_the_sample_misses_them() -> None:
    result = data.lines(PANEL, "x", sample=2, seed=0, highlight=[14, 13])
    assert {13, 14} <= {int(line.label) for line in result.lines}
    assert result.selection.highlight.size == 2


def test_units_can_be_listed_or_ranked_by_the_variable() -> None:
    assert [line.label for line in data.lines(PANEL, "x", units=[4, 2]).lines] == [2, 4]
    top = data.lines(PANEL, "x", units="top", sample=3)
    means = PANEL.frame.groupby("id")["x"].mean().nlargest(3).index.tolist()
    assert sorted(int(line.label) for line in top.lines) == sorted(means)


def test_without_a_variable_the_first_one_that_changes_over_time_is_chosen() -> None:
    with pytest.warns(Warning, match="chosen among"):
        result = data.lines(PANEL)
    assert result.variable == "x" and result.automatic
    assert not data.lines(PANEL, "x").automatic


def test_a_bad_option_is_named_in_the_error() -> None:
    with pytest.raises(VizError, match="not found in the panel"):
        data.lines(PANEL, "x", units=[99])
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.lines(PANEL, "x", time=(1990, 1991))
    with pytest.raises(VizError, match="obligatoire|sample"):
        data.lines(PANEL, "x", sample=0, lang="fr")


def test_the_result_is_frozen_and_tabulates_what_is_drawn() -> None:
    result = data.lines(PANEL, "x", sample=3, seed=1)
    assert isinstance(result, LinesData)
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
    table = result.to_frame()
    assert list(table.columns) == ["unit", "position", "x"]
    assert len(table) == sum(line.values.size for line in result.lines)
    assert data.lines(PANEL, "x", units=[1]).to_frame().shape[1] == 3


def test_period_mean_ignores_missing_values_and_masked_rows() -> None:
    periods, mean = period_mean(
        np.array([0, 0, 1, 1, 2]),
        np.array([1.0, np.nan, 2.0, 4.0, np.nan]),
        np.array([True, True, True, True, True]),
    )
    assert periods.tolist() == [0, 1, 2]
    assert mean[:2].tolist() == [1.0, 3.0] and np.isnan(mean[2])
    periods, mean = period_mean(
        np.array([0, 1, 2]), np.array([1.0, 2.0, 3.0]), np.array([False, True, True])
    )
    assert periods.tolist() == [1, 2] and mean.tolist() == [2.0, 3.0]
