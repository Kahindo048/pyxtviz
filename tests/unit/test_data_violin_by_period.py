"""The computation behind ``violin_by_period``: quartiles against pandas, densities by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _compat import integral
from _panels import synthetic_panel, unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError, VizWarning
from pyxtviz.data.distributions.violin_by_period import GRID_POINTS, MAX_KDE

NAN = np.nan


def two_period_panel() -> xt.PanelData:
    """Period 1: 1, 2, 3, 4; period 2: one value (7) and a missing one; period 3: 5, 5, 5."""
    rows = [
        ("A", 1, 1.0),
        ("B", 1, 2.0),
        ("C", 1, 3.0),
        ("D", 1, 4.0),
        ("A", 2, 7.0),
        ("B", 2, NAN),
        ("A", 3, 5.0),
        ("B", 3, 5.0),
        ("C", 3, 5.0),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.violin_by_period(two_period_panel(), "x").variable == "x"
    assert "violin_by_period" in data.computation_names()


def test_the_summary_of_each_period_is_computed_by_hand() -> None:
    result = data.violin_by_period(two_period_panel(), "x")
    assert result.positions.tolist() == [0, 1, 2] and result.n_obs.tolist() == [4, 1, 3]
    assert result.minimum.tolist() == [1.0, 7.0, 5.0] and result.maximum.tolist() == [4.0, 7.0, 5.0]
    assert result.q1.tolist() == [1.75, 7.0, 5.0] and result.median.tolist() == [2.5, 7.0, 5.0]
    assert result.q3.tolist() == [3.25, 7.0, 5.0]


def test_a_period_with_one_value_or_identical_values_has_no_density() -> None:
    result = data.violin_by_period(two_period_panel(), "x")
    assert np.isfinite(result.density[0]).any()
    assert np.isnan(result.density[1]).all() and np.isnan(result.density[2]).all()


def test_the_quartiles_are_those_of_pandas_on_a_random_panel() -> None:
    panel = unbalanced_panel()
    result = data.violin_by_period(panel, "x")
    table = panel.frame.groupby("t")["x"].describe()
    np.testing.assert_allclose(result.median, table["50%"])
    np.testing.assert_allclose(result.q1, table["25%"])
    np.testing.assert_allclose(result.q3, table["75%"])
    np.testing.assert_allclose(result.minimum, table["min"])
    assert result.n_obs.tolist() == table["count"].astype(int).tolist()


def test_the_density_of_a_large_normal_sample_is_the_normal_density() -> None:
    values = np.random.default_rng(1).normal(size=4_000)
    frame = pd.DataFrame({"id": range(4_000), "t": 1, "x": values})
    result = data.violin_by_period(xt.xtset(frame, "id", "t"), "x")
    near = np.abs(result.grid) < 1.0  # where the estimate is good
    expected = np.exp(-(result.grid[near] ** 2) / 2) / np.sqrt(2 * np.pi)
    np.testing.assert_allclose(result.density[0][near], expected, atol=0.03)
    area = integral(np.nan_to_num(result.density[0]), result.grid)
    assert area == pytest.approx(1.0, abs=0.02)  # the grid covers the sample, so it is a density


def test_the_density_is_only_where_the_period_was_observed() -> None:
    result = data.violin_by_period(two_period_panel(), "x")
    outside = (result.grid < 1.0) | (result.grid > 4.0)
    assert np.isnan(result.density[0][outside]).all()
    assert len(result.grid) == GRID_POINTS and np.all(np.diff(result.grid) > 0)
    assert result.grid[0] < 1.0 and result.grid[-1] > 7.0  # one grid for all the periods


def test_a_large_period_is_sampled_for_the_density_but_not_for_the_quartiles() -> None:
    panel = synthetic_panel(MAX_KDE + 1_000, 2, seed=2)
    first = data.violin_by_period(panel, "growth")
    again = data.violin_by_period(panel, "growth")
    assert first.n_obs.tolist() == [MAX_KDE + 1_000] * 2
    np.testing.assert_array_equal(first.density, again.density)  # reproducible
    exact = panel.frame.groupby("year")["growth"].median()
    np.testing.assert_allclose(first.median, exact)  # all the values, not the sample


def test_the_time_window_keeps_the_periods_asked_for() -> None:
    result = data.violin_by_period(two_period_panel(), "x", time=(2, 3))
    assert result.positions.tolist() == [1, 2]
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.violin_by_period(two_period_panel(), "x", time=(2010, 2012))


def test_a_variable_with_no_value_is_refused_and_the_variable_can_be_chosen() -> None:
    frame = pd.DataFrame({"id": [1, 2], "t": [1, 1], "x": [NAN, NAN], "y": [1.0, 2.0]})
    panel = xt.xtset(frame, "id", "t")
    with pytest.raises(VizError, match="no observed value"):
        data.violin_by_period(panel, "x")
    assert data.violin_by_period(panel, "y").automatic is False
    with pytest.warns(VizWarning, match="chosen among"):  # growth, among several that change
        assert data.violin_by_period(synthetic_panel(6, 3)).automatic is True


def test_the_table_and_the_frozen_result() -> None:
    result = data.violin_by_period(two_period_panel(), "x")
    frame = result.to_frame()
    assert list(frame.columns) == ["n_obs", "min", "q1", "median", "q3", "max"]
    assert frame.index.name == "position" and len(frame) == 3
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
