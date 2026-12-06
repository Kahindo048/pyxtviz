"""The computation behind ``growth_distribution``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.growth_distribution import MAX_OUTLIERS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
FULL = synthetic_panel(60, 12, seed=2)  # no holes: pandas takes the previous row, not the period


def hand_panel() -> xt.PanelData:
    """Four units over 3 periods: levels 100/110/121 (+10 %), 50/50/100, 10/20/10, 0/5/5."""
    levels = {"A": (100, 110, 121), "B": (50, 50, 100), "C": (10, 20, 10), "D": (0, 5, 5)}
    rows = [(u, t, float(v)) for u, vs in levels.items() for t, v in enumerate(vs, 1)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.growth_distribution(PANEL, "output").variable == "output"
    assert "growth_distribution" in data.computation_names()


def test_the_percentiles_of_the_growth_rates_are_written_by_hand() -> None:
    result = data.growth_distribution(hand_panel(), "x")
    # period 2: rates 10 %, 0 %, 100 % (D has a zero before it: no rate);
    # period 3: rates 10 %, 100 %, -50 % and 0 %
    assert result.positions.tolist() == [1, 2] and result.n_obs.tolist() == [3, 4]
    assert result.median.tolist() == [pytest.approx(0.1), pytest.approx(0.05)]
    assert result.q1[0] == pytest.approx(0.05) and result.q3[0] == pytest.approx(0.55)


def test_the_rates_and_percentiles_are_those_of_pandas() -> None:
    result = data.growth_distribution(FULL, "output")
    frame = FULL.frame.sort_values(["country", "year"]).copy()
    frame["rate"] = frame.groupby("country")["output"].pct_change(fill_method=None)
    grouped = frame.groupby("year")["rate"]
    np.testing.assert_allclose(result.median, grouped.median().dropna().to_numpy())
    np.testing.assert_allclose(result.p95, grouped.quantile(0.95).dropna().to_numpy())
    assert result.n_obs.tolist() == grouped.count()[grouped.count() > 0].tolist()


def test_a_hole_in_the_calendar_gives_no_rate() -> None:
    rows = [("A", 1, 1.0), ("A", 2, 2.0), ("A", 4, 4.0), ("A", 5, 5.0)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    result = data.growth_distribution(panel, "x")
    assert result.positions.tolist() == [1, 4]  # 2 over 1, and 5 over 4: 3 and 4 follow a hole


def test_the_log_difference_and_the_number_of_periods_are_used() -> None:
    log = data.growth_distribution(FULL, "output", log=True)
    frame = FULL.frame.sort_values(["country", "year"]).copy()
    frame["rate"] = np.log(frame["output"]).groupby(frame["country"]).diff()
    np.testing.assert_allclose(
        log.median, frame.groupby("year")["rate"].median().dropna().to_numpy()
    )
    two = data.growth_distribution(FULL, "output", periods=2)
    assert two.positions[0] == 2 and two.periods == 2 and log.log


def test_the_outliers_are_the_values_beyond_the_whiskers() -> None:
    result = data.growth_distribution(PANEL, "output")
    where = np.searchsorted(result.positions, result.outlier_position)
    beyond = (result.outlier_value < result.p05[where]) | (result.outlier_value > result.p95[where])
    assert beyond.all() and result.n_outliers >= result.outlier_value.size
    assert result.outlier_value.size <= MAX_OUTLIERS
    spread = np.abs(result.outlier_value - result.median[where])
    assert np.all(np.diff(spread) <= 1e-12)  # the most extreme first


def test_a_time_window_keeps_its_periods() -> None:
    result = data.growth_distribution(PANEL, "output", time=(2003, 2006))
    assert result.positions.tolist() == [3, 4, 5, 6] and result.to_frame().shape == (4, 6)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of periods from 1 to 20"):
        data.growth_distribution(PANEL, "output", periods=0)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes de 1 à 20"):
        data.growth_distribution(PANEL, "output", periods=99, lang="fr")
    cross = xt.xtset(pd.DataFrame({"id": range(5), "t": 1, "x": range(1, 6)}), "id", "t")
    with pytest.raises(VizError, match="no growth rate of 'x' can be computed"):
        data.growth_distribution(cross, "x")
