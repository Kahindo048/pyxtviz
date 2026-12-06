"""The computation behind ``period_summary``: against pandas, and by hand on a small panel."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 10, drop=0.1, seed=4)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.period_summary(PANEL, "growth").variable == "growth"
    assert "period_summary" in data.computation_names()


def test_every_statistic_is_that_of_pandas_by_period() -> None:
    result = data.period_summary(PANEL, "growth")
    grouped = PANEL.frame.groupby("year")["growth"]
    np.testing.assert_allclose(result.mean, grouped.mean())
    np.testing.assert_allclose(result.median, grouped.median())
    for name, probability in (("p05", 0.05), ("q1", 0.25), ("q3", 0.75), ("p95", 0.95)):
        np.testing.assert_allclose(getattr(result, name), grouped.quantile(probability))
    assert result.n_obs.tolist() == grouped.count().tolist()
    assert result.positions.tolist() == list(range(10))


def test_the_percentiles_are_ordered_in_every_period() -> None:
    result = data.period_summary(PANEL, "growth")
    assert (result.p05 <= result.q1).all() and (result.q1 <= result.median).all()
    assert (result.median <= result.q3).all() and (result.q3 <= result.p95).all()


def test_a_period_is_counted_by_hand() -> None:
    frame = pd.DataFrame(
        {
            "id": list("ABCDE") + list("ABC"),
            "t": [1] * 5 + [2] * 3,
            "x": [1.0, 2.0, 3.0, 4.0, 10.0, np.nan, 5.0, 7.0],
        }
    )
    result = data.period_summary(xt.xtset(frame, "id", "t"), "x")
    assert result.n_obs.tolist() == [5, 2] and result.mean.tolist() == [4.0, 6.0]
    assert result.median.tolist() == [3.0, 6.0] and result.q1.tolist() == [2.0, 5.5]
    assert result.q3.tolist() == [4.0, 6.5]  # numpy percentiles: 25th and 75th of 1, 2, 3, 4, 10


def test_a_period_with_no_value_has_nan_and_a_zero_count() -> None:
    frame = pd.DataFrame({"id": ["A", "B", "A"], "t": [1, 1, 2], "x": [1.0, 3.0, np.nan]})
    result = data.period_summary(xt.xtset(frame, "id", "t"), "x")
    assert result.n_obs.tolist() == [2, 0]
    assert np.isnan(result.mean[1]) and np.isnan(result.median[1])


def test_the_time_window_keeps_the_periods_asked_for() -> None:
    result = data.period_summary(PANEL, "growth", time=(2002, 2004))
    assert result.positions.tolist() == [2, 3, 4] and result.window.is_restricted
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.period_summary(PANEL, "growth", time=(2090, 2095))


def test_the_table_and_the_frozen_result() -> None:
    result = data.period_summary(PANEL, "growth")
    frame = result.to_frame()
    assert list(frame.columns) == ["n_obs", "mean", "p05", "q1", "median", "q3", "p95"]
    assert frame.index.name == "position" and len(frame) == 10
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
