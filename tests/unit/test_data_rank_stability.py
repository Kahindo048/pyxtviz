"""The computation behind ``rank_stability``: by hand, and against scipy and pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.stats import spearmanr

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.rank_stability import MAX_PERIODS, MIN_COMMON

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Six units, 3 periods: period 2 keeps the order of period 1, period 3 reverses it."""
    rows = []
    for u in range(1, 7):
        rows += [(u, 1, float(u)), (u, 2, float(10 * u)), (u, 3, float(-u))]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.rank_stability(PANEL, "output").variable == "output"
    assert "rank_stability" in data.computation_names()


def test_the_same_order_is_one_and_the_reversed_order_minus_one() -> None:
    result = data.rank_stability(hand_panel(), "x")
    assert result.positions.tolist() == [0, 1, 2] and MIN_COMMON == 5
    np.testing.assert_allclose(result.rho, [[1, 1, -1], [1, 1, -1], [-1, -1, 1]])
    assert result.n_common.tolist() == [[6, 6, 6], [6, 6, 6], [6, 6, 6]]
    assert result.mean_consecutive == pytest.approx(0.0)  # (1 + -1) / 2
    assert result.consecutive.tolist() == [1.0, -1.0]


def test_the_correlations_are_those_of_scipy_on_the_common_units() -> None:
    result = data.rank_stability(PANEL, "output")
    wide = PANEL.frame.pivot(index="country", columns="year", values="output")
    for a, b in ((0, 1), (0, 11), (3, 7)):
        both = wide[[2000 + a, 2000 + b]].dropna()
        assert result.rho[a, b] == pytest.approx(
            spearmanr(both.iloc[:, 0], both.iloc[:, 1]).statistic
        )
        assert result.n_common[a, b] == len(both)
    np.testing.assert_allclose(result.rho, result.rho.T)  # symmetric
    assert np.all(np.diag(result.rho) == 1.0)


def test_ties_share_the_average_rank() -> None:
    rows = [(u, 1, float(v)) for u, v in enumerate((1, 1, 2, 2, 3, 3))]
    rows += [(u, 2, float(v)) for u, v in enumerate((1, 2, 3, 4, 5, 6))]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    result = data.rank_stability(panel, "x")
    expected = spearmanr([1, 1, 2, 2, 3, 3], [1, 2, 3, 4, 5, 6]).statistic
    assert result.rho[0, 1] == pytest.approx(expected)


def test_many_periods_are_thinned_evenly_and_the_count_of_all_is_kept() -> None:
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {"id": np.repeat(range(20), 30), "t": np.tile(range(30), 20), "x": rng.normal(size=600)}
    )
    result = data.rank_stability(xt.xtset(frame, "id", "t"), "x")
    assert result.positions.size == MAX_PERIODS and result.n_periods == 30
    assert result.positions[0] == 0 and result.positions[-1] == 29


def test_a_time_window_keeps_its_periods_and_the_frame_is_square() -> None:
    result = data.rank_stability(PANEL, "output", time=(2003, 2006))
    assert result.positions.tolist() == [3, 4, 5, 6] and result.to_frame().shape == (4, 4)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    few = xt.xtset(pd.DataFrame({"id": range(3), "t": 1, "x": [1.0, 2, 3]}), "id", "t")
    with pytest.raises(VizError, match="fewer than 2 periods of 'x' have 5 units"):
        data.rank_stability(few, "x")
    with pytest.raises(VizError, match="moins de 2 périodes de 'x' ont 5 unités"):
        data.rank_stability(few, "x", lang="fr")
