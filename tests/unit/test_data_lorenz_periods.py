"""The computation behind ``lorenz_periods``: by hand, and against numpy."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.lorenz_periods import MAX_PERIODS, MAX_POINTS, MIN_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Period 1: equal values; period 2: one unit holds everything; period 3: 1, 2, 3, 4, 10."""
    rows = [(u, 1, 5.0) for u in range(5)]
    rows += [(u, 2, 100.0 if u == 0 else 0.0) for u in range(5)]
    rows += [(u, 3, v) for u, v in enumerate((1.0, 2.0, 3.0, 4.0, 10.0))]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def gini(values: np.ndarray) -> float:
    """Gini as the mean absolute difference over twice the mean (the other textbook formula)."""
    diff = np.abs(values[:, None] - values[None, :]).sum()
    return float(diff / (2 * values.size**2 * values.mean()))


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.lorenz_periods(PANEL, "output").variable == "output"
    assert "lorenz_periods" in data.computation_names()


def test_the_curves_and_the_gini_are_written_by_hand() -> None:
    result = data.lorenz_periods(hand_panel(), "x")
    assert result.positions.tolist() == [0, 1, 2] and result.n.tolist() == [5, 5, 5]
    np.testing.assert_allclose(result.population[0], [0, 0.2, 0.4, 0.6, 0.8, 1.0])
    np.testing.assert_allclose(result.share[0], [0, 0.2, 0.4, 0.6, 0.8, 1.0])  # equality
    np.testing.assert_allclose(result.share[1], [0, 0, 0, 0, 0, 1.0])  # one unit holds everything
    np.testing.assert_allclose(result.share[2], [0, 0.05, 0.15, 0.30, 0.50, 1.0])  # 1 2 3 4 10 / 20
    assert result.gini[0] == pytest.approx(0.0, abs=1e-12)
    assert result.gini[1] == pytest.approx(0.8)  # (n - 1) / n
    assert result.gini[2] == pytest.approx(gini(np.array([1.0, 2, 3, 4, 10])))


def test_the_gini_of_each_period_is_the_mean_absolute_difference_formula() -> None:
    result = data.lorenz_periods(PANEL, "output")
    for position, value in zip(result.positions, result.gini, strict=True):
        values = PANEL.frame.loc[PANEL.frame["year"] == 2000 + position, "output"].to_numpy()
        assert value == pytest.approx(gini(values))


def test_the_curve_runs_from_the_origin_to_one_and_stays_under_the_diagonal() -> None:
    result = data.lorenz_periods(PANEL, "output")
    for p, share in zip(result.population, result.share, strict=True):
        assert p[0] == 0 == share[0] and p[-1] == 1 and share[-1] == pytest.approx(1.0)
        assert np.all(share <= p + 1e-12) and np.all(np.diff(share) >= 0)


def test_five_periods_are_spread_evenly_and_the_count_of_all_is_kept() -> None:
    result = data.lorenz_periods(PANEL, "output")
    assert result.positions.tolist() == [0, 3, 6, 8, 11] and result.n_periods == 12
    assert len(result.positions) == MAX_PERIODS


def test_a_big_period_is_drawn_at_a_few_points_but_its_gini_uses_every_unit() -> None:
    rng = np.random.default_rng(0)
    n = 5_000
    frame = pd.DataFrame({"id": np.arange(n), "t": 1, "x": rng.pareto(3.0, size=n) + 1.0})
    result = data.lorenz_periods(xt.xtset(frame, "id", "t"), "x")
    assert result.population[0].size <= MAX_POINTS and result.gini[0] == pytest.approx(
        gini(frame["x"].to_numpy())
    )


def test_a_time_window_keeps_its_periods() -> None:
    result = data.lorenz_periods(PANEL, "output", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5] and result.to_frame().shape == (3, 2)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="negative value"):
        data.lorenz_periods(PANEL, "growth")
    with pytest.raises(VizError, match="valeur"):
        data.lorenz_periods(PANEL, "growth", lang="fr")
    few = xt.xtset(pd.DataFrame({"id": range(3), "t": 1, "x": [1.0, 2, 3]}), "id", "t")
    with pytest.raises(VizError, match=f"no period has {MIN_UNITS} units"):
        data.lorenz_periods(few, "x")
