"""The computation behind ``seasonality``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.seasonality import MAX_SEASON

ANNUAL = synthetic_panel(40, 12, drop=0.1, seed=2)


def monthly_panel(n_months: int = 36, units: int = 6, seed: int = 0) -> xt.PanelData:
    rng = np.random.default_rng(seed)
    months = pd.date_range("2000-01-01", periods=n_months, freq="MS")
    effect = np.tile([2.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -2.0], n_months // 12 + 1)[:n_months]
    frame = pd.DataFrame(
        {
            "id": np.repeat(range(units), n_months),
            "d": np.tile(months, units),
            "y": np.tile(effect, units) + rng.normal(scale=0.1, size=units * n_months),
        }
    )
    return xt.xtset(frame, "id", "d")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.seasonality(ANNUAL, "growth", season=4).variable == "growth"
    assert "seasonality" in data.computation_names()


def test_a_monthly_calendar_is_cut_in_twelve_months_and_years() -> None:
    result = data.seasonality(monthly_panel(), "y", within=False)
    assert result.season == 12 and result.phase_names[:2] == ("Jan", "Feb")
    assert result.cycles.tolist() == [2000, 2001, 2002] and result.mean.shape == (12, 3)
    assert result.phase_mean[0] == pytest.approx(2.0, abs=0.1)  # January is high
    assert result.phase_mean[11] == pytest.approx(-2.0, abs=0.1)  # December is low
    assert abs(result.phase_mean[5]) < 0.1 and result.amplitude == pytest.approx(4.0, abs=0.2)


def test_the_means_are_those_of_pandas_by_month_and_year() -> None:
    panel = monthly_panel()
    result = data.seasonality(panel, "y", within=False)
    frame = panel.frame
    expected = frame.groupby([frame["d"].dt.month, frame["d"].dt.year])["y"].mean().unstack()
    np.testing.assert_allclose(result.mean, expected.to_numpy())
    np.testing.assert_allclose(result.phase_mean, frame.groupby(frame["d"].dt.month)["y"].mean())
    assert result.n_obs.tolist() == [18] * 12


def test_the_deviations_from_the_unit_mean_remove_the_level_of_the_units() -> None:
    panel = monthly_panel()
    frame = panel.frame.copy()
    frame["y"] = frame["y"] + (frame["id"] * 10)  # a different level in each unit
    shifted = xt.xtset(frame, "id", "d")
    raw = data.seasonality(shifted, "y", within=False)
    centred = data.seasonality(shifted, "y")
    assert abs(np.nanmean(raw.phase_mean) - np.nanmean(centred.phase_mean)) > 20
    np.testing.assert_allclose(
        centred.phase_mean, data.seasonality(panel, "y").phase_mean, atol=1e-9
    )
    assert centred.within and not raw.within


def test_a_quarterly_calendar_has_four_phases() -> None:
    quarters = pd.date_range("2000-01-01", periods=12, freq="QS")
    frame = pd.DataFrame(
        {
            "id": np.repeat(range(4), 12),
            "d": np.tile(quarters, 4),
            "y": np.tile(np.tile([1.0, 2, 3, 4], 3), 4),
        }
    )
    result = data.seasonality(xt.xtset(frame, "id", "d"), "y", within=False)
    assert result.season == 4 and result.phase_names == ("Q1", "Q2", "Q3", "Q4")
    assert result.phase_mean.tolist() == [1.0, 2.0, 3.0, 4.0] and result.cycles.tolist() == [
        2000,
        2001,
        2002,
    ]


def test_an_annual_panel_needs_the_length_of_the_cycle_and_cuts_by_position() -> None:
    result = data.seasonality(ANNUAL, "growth", season=4)
    assert result.season == 4 and result.phase_names[0] == "phase 1"
    assert result.cycles.tolist() == [0, 1, 2] and result.mean.shape == (4, 3)
    frame = ANNUAL.frame
    position = frame["year"] - 2000
    centred = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    expected = centred.groupby(position % 4).mean()
    np.testing.assert_allclose(result.phase_mean, expected.to_numpy())


def test_a_time_window_keeps_its_periods() -> None:
    result = data.seasonality(monthly_panel(), "y", time=("2000-01", "2001-12"))
    assert result.cycles.tolist() == [2000, 2001]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match=rf"give a whole number of periods from 2 to {MAX_SEASON}"):
        data.seasonality(ANNUAL, "growth", season=1)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes de 2 à 12"):
        data.seasonality(ANNUAL, "growth", season=99, lang="fr")
    with pytest.raises(VizError, match="is not monthly or quarterly: give season="):
        data.seasonality(ANNUAL, "growth")
    with pytest.raises(VizError, match="fewer than one cycle of 12"):
        data.seasonality(monthly_panel(), "y", time=("2000-01", "2000-05"))
