"""The computation behind ``cross_corr``: against pandas shifts, and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.cross_corr import MAX_LAG

PANEL = synthetic_panel(40, 12, drop=0.0, seed=2)


def leading_panel() -> xt.PanelData:
    """y is x one period later (y_t = x_{t-1}) in 10 units over 8 periods, x is noise."""
    rng = np.random.default_rng(1)
    rows = []
    for unit in range(10):
        x = rng.normal(size=8)
        y = np.concatenate([[rng.normal()], x[:-1]])
        rows += [(unit, t, x[t], y[t]) for t in range(8)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.cross_corr(PANEL, "income", "growth").x_name == "income"
    assert "cross_corr" in data.computation_names()


def test_x_that_leads_y_by_one_period_peaks_at_lag_one() -> None:
    result = data.cross_corr(leading_panel(), "x", "y", max_lag=3)
    assert result.lags.tolist() == [-3, -2, -1, 0, 1, 2, 3]
    assert result.overall[4] == pytest.approx(1.0)  # y_{t+1} = x_t exactly
    assert result.best_lag == 1 and result.n[4] == 70  # 10 units x 7 pairs
    assert np.abs(result.overall[[0, 1, 2, 3, 5, 6]]).max() < 0.5


def test_the_correlations_are_those_of_pandas_on_shifted_series() -> None:
    result = data.cross_corr(PANEL, "income", "growth", max_lag=3)
    frame = PANEL.frame.sort_values(["country", "year"]).copy()
    for col in ("income", "growth"):
        frame[col + "_w"] = frame[col] - frame.groupby("country")[col].transform("mean")
    for k, overall, within, n in zip(
        result.lags, result.overall, result.within, result.n, strict=True
    ):
        shifted = frame.groupby("country")["growth"].shift(-int(k))
        shifted_w = frame.groupby("country")["growth_w"].shift(-int(k))
        both = frame["income"].notna() & shifted.notna()
        assert n == both.sum()
        assert overall == pytest.approx(frame.loc[both, "income"].corr(shifted[both]))
        assert within == pytest.approx(frame.loc[both, "income_w"].corr(shifted_w[both]))


def test_the_band_is_the_limit_of_a_null_correlation() -> None:
    result = data.cross_corr(PANEL, "income", "growth", max_lag=2)
    np.testing.assert_allclose(result.band, 1.959963984540054 / np.sqrt(result.n))
    assert result.to_frame().columns.tolist() == ["overall", "within", "n", "band"]


def test_holes_are_counted_on_the_calendar() -> None:
    rows = [(1, 1, 1.0, 5.0), (1, 2, 2.0, 6.0), (1, 4, 3.0, 8.0), (1, 5, 4.0, 9.0)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")
    result = data.cross_corr(panel, "x", "y", max_lag=2)
    assert result.n[result.lags.tolist().index(1)] == 2  # 1 -> 2 and 4 -> 5; 2 -> 4 is two apart
    assert result.n[result.lags.tolist().index(2)] == 1  # only 2 -> 4 is two periods apart


def test_a_time_window_keeps_the_pairs_inside_it() -> None:
    narrow = data.cross_corr(PANEL, "income", "growth", max_lag=2, time=(2000, 2004))
    assert narrow.n[2] == 40 * 5  # lag 0: every row of the five periods


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match=rf"give a whole number of periods from 1 to {MAX_LAG}"):
        data.cross_corr(PANEL, "income", "growth", max_lag=0)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes de 1 à 20"):
        data.cross_corr(PANEL, "income", "growth", max_lag=99, lang="fr")
