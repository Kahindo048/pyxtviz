"""The computation behind ``rejection_rates``: the draws by hand, and against a manual loop."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.rejection_rates import BURN_IN, draw_series

PANEL = synthetic_panel(30, 12, drop=0.1, seed=2)
BALANCED = synthetic_panel(30, 12, drop=0.0, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.rejection_rates(BALANCED, replications=10).tests == ("pesaran_cd",)
    assert "rejection_rates" in data.computation_names()


def test_a_dependent_series_is_the_factor_times_the_loading_plus_the_shock() -> None:
    shocks = np.arange(2 * 5, dtype=float).reshape(2, 5)  # 2 units, 3 periods and 2 of burn-in
    factor = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    unit, period = np.array([0, 0, 1, 1]), np.array([0, 2, 1, 2])  # unit 0 misses period 1
    out = draw_series("dependence", 2.0, shocks, factor, unit, period)
    # the calendar spans 3 periods, so the 5 - 3 = 2 first shocks are the burn-in
    expected = [
        2 * 30 + shocks[0, 2],
        2 * 50 + shocks[0, 4],
        2 * 40 + shocks[1, 3],
        2 * 50 + shocks[1, 4],
    ]
    np.testing.assert_allclose(out, expected)


def test_an_autoregressive_series_follows_its_recursion_and_the_null_is_a_random_walk() -> None:
    shocks = np.array([[1.0, 2.0, -1.0, 0.5, 3.0]])
    unit, period = np.array([0, 0, 0]), np.array([0, 1, 2])
    walk = draw_series("unit_root", 0.0, shocks, shocks[0], unit, period)
    np.testing.assert_allclose(walk, np.cumsum(shocks[0])[2:])  # sums from the first burn-in
    ar = draw_series("unit_root", 0.5, shocks, shocks[0], unit, period)
    y = [1.0]
    for e in shocks[0, 1:]:
        y.append(0.5 * y[-1] + e)
    np.testing.assert_allclose(ar, y[2:])


def test_the_correlation_between_units_is_the_one_of_the_loading() -> None:
    rng = np.random.default_rng(0)
    shocks, factor = rng.standard_normal((2, 40_000)), rng.standard_normal(40_000)
    unit = np.repeat([0, 1], 40_000 - BURN_IN)
    period = np.tile(np.arange(40_000 - BURN_IN), 2)
    out = draw_series("dependence", 1.0, shocks, factor, unit, period).reshape(2, -1)
    assert np.corrcoef(out)[0, 1] == pytest.approx(0.5, abs=0.02)  # 1 / (1 + 1)


def test_the_rates_are_those_of_a_manual_loop_on_panels_built_by_hand() -> None:
    result = data.rejection_rates(PANEL, replications=10, strengths=[0, 0.3], max_units=30)
    index = PANEL.index
    frame = pd.DataFrame(
        {"unit": index.unit_labels[index.unit], "period": np.asarray(index.rank)}
    ).sort_values(["unit", "period"])
    unit = pd.factorize(frame["unit"])[0]
    period = frame["period"].to_numpy()
    period = period - period.min()
    rng = np.random.default_rng(0)
    steps = BURN_IN + int(period.max()) + 1
    rng.standard_normal((30, steps)), rng.standard_normal(steps)  # the probe of the computation
    hits = np.zeros(2)
    for _ in range(10):
        shocks, factor = rng.standard_normal((30, steps)), rng.standard_normal(steps)
        for j, strength in enumerate([0.0, 0.3]):
            values = draw_series("dependence", strength, shocks, factor, unit, period)
            built = xt.xtset(frame.assign(y=values), "unit", "period")
            hits[j] += xt.run_test("pesaran_cd", built, "y").pvalue < 0.05
    np.testing.assert_allclose(result.rates[0], hits / 10)
    assert result.n_run.tolist() == [[10, 10]]


def test_the_size_is_near_the_level_and_the_power_grows_with_the_strength() -> None:
    result = data.rejection_rates(PANEL, replications=300, max_units=30, sim_seed=4)
    assert abs(result.size[0] - 0.05) < 2 * result.band + 0.02
    assert result.power[0] > 0.9 and np.all(np.diff(result.rates[0]) >= -0.06)
    assert result.band == pytest.approx(1.96 * np.sqrt(0.05 * 0.95 / 300))
    assert result.n_units == 30 and result.n_units_total == 30 and result.n_periods == 12


def test_a_unit_root_test_is_oversized_on_a_short_panel_and_has_power_on_a_long_one() -> None:
    short = data.rejection_rates(
        PANEL, tests=["fisher"], replications=40, strengths=[0, 0.3], max_units=30
    )
    assert short.scenario == "unit_root" and short.size[0] > 0.2  # far above 5 % at T = 12
    long = synthetic_panel(30, 60, drop=0.1, seed=2)
    result = data.rejection_rates(
        long, tests=["fisher"], replications=40, strengths=[0, 0.3], max_units=30
    )
    assert result.power[0] > result.size[0]


def test_the_same_seed_gives_the_same_rates_and_another_one_does_not() -> None:
    one = data.rejection_rates(PANEL, replications=20, max_units=20, sim_seed=1)
    again = data.rejection_rates(PANEL, replications=20, max_units=20, sim_seed=1)
    other = data.rejection_rates(PANEL, replications=20, max_units=20, sim_seed=2)
    np.testing.assert_array_equal(one.rates, again.rates)
    assert not np.array_equal(one.rates, other.rates)


def test_a_panel_with_more_units_is_simulated_on_a_sample_and_it_says_so() -> None:
    big = synthetic_panel(80, 8, drop=0.0, seed=2)
    result = data.rejection_rates(big, replications=10, max_units=25)
    assert (result.n_units, result.n_units_total) == (25, 80)


def test_a_test_that_cannot_run_on_the_shape_of_the_panel_is_kept_with_its_reason() -> None:
    result = data.rejection_rates(
        PANEL, tests=["fisher", "harris_tzavalis"], replications=10, strengths=[0, 0.2]
    )
    assert result.ran.tolist() == [True, False]
    assert "balanced" in result.reasons[1] and result.reasons[0] == ""
    assert np.isnan(result.rates[1]).all() and result.n_run[1].sum() == 0
    table = result.to_frame()
    assert table.index.names == ["test", "strength"] and set(table.index.get_level_values(0)) == {
        "fisher"
    }
    assert list(table.columns) == ["rate", "error", "runs"]
    with pytest.raises(VizError, match="can be run"):
        data.rejection_rates(PANEL, tests=["harris_tzavalis"], replications=10)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="level must be"):
        data.rejection_rates(PANEL, level=1.5)
    with pytest.raises(VizError, match="level doit"):
        data.rejection_rates(PANEL, level=0, lang="fr")
    with pytest.raises(VizError, match="replications must be"):
        data.rejection_rates(PANEL, replications=3)
    with pytest.raises(VizError, match="max_units must be"):
        data.rejection_rates(PANEL, max_units=2)
    with pytest.raises(VizError, match="same kind"):
        data.rejection_rates(PANEL, tests=["pesaran_cd", "fisher"])
    with pytest.raises(VizError, match="same kind"):
        data.rejection_rates(PANEL, tests=["wooldridge"])
    with pytest.raises(VizError, match="starting at 0"):
        data.rejection_rates(PANEL, strengths=[0.1, 0.2])
    with pytest.raises(VizError, match="below 1"):
        data.rejection_rates(PANEL, tests=["fisher"], strengths=[0, 1.0])
    with pytest.raises(VizError, match="needs a declared panel"):
        data.rejection_rates(object())
