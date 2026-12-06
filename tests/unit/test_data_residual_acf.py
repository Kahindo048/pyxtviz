"""The computation behind ``residual_acf``: by hand, and against ``wooldridge`` of ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy import stats

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.residual_acf import slope_test

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def ar_panel(rho: float, units: int = 100, periods: int = 12, seed: int = 0) -> xt.PanelData:
    """Errors with first-order autocorrelation ``rho`` in each unit."""
    rng = np.random.default_rng(seed)
    e = np.zeros((units, periods))
    e[:, 0] = rng.normal(size=units)
    for t in range(1, periods):
        e[:, t] = rho * e[:, t - 1] + rng.normal(size=units)
    frame = pd.DataFrame(
        {
            "id": np.repeat(np.arange(units), periods),
            "t": np.tile(np.arange(periods), units),
            "e": e.ravel(),
            "x": rng.normal(size=units * periods),
        }
    )
    frame["y"] = 2.0 * frame["x"] + frame["e"]
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.residual_acf(PANEL, "growth").variable == "growth"
    assert "residual_acf" in data.computation_names()


def test_the_slope_test_is_written_by_hand() -> None:
    nan = np.nan
    residual = np.array([nan, 1.0, -1.0, 2.0, nan, 2.0, -2.0, 1.0])
    previous = np.array([-1, 0, 1, 2, -1, 4, 5, 6])
    unit = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    result = slope_test(residual, previous, unit)
    assert result is not None
    # pairs (residual, lag): (-1, 1) (2, -1) in unit 0 and (-2, 2) (1, -2) in unit 1
    assert result.slope == pytest.approx(-0.9) and result.n_pairs == 4 and result.n_units == 2
    assert result.stderr == pytest.approx(np.sqrt(2 * 2.88 / 100))
    assert result.statistic == pytest.approx(0.16 / 0.0576)
    assert result.pvalue == pytest.approx(float(stats.f.sf(0.16 / 0.0576, 1, 1)))


def test_the_slope_test_is_none_with_fewer_than_two_units_or_no_variation() -> None:
    residual = np.array([np.nan, 1.0, -1.0])
    assert slope_test(residual, np.array([-1, 0, 1]), np.array([0, 0, 0])) is None
    zero = np.zeros(4)
    assert slope_test(zero, np.array([-1, 0, -1, 2]), np.array([0, 0, 1, 1])) is None


def test_the_slope_test_is_the_wooldridge_test_of_pyxtpanel_on_its_residuals() -> None:
    panel = ar_panel(0.5)
    arrays = panel.arrays(["y", "x"])
    previous = arrays.lag_index(1)
    rows = np.flatnonzero(previous >= 0)
    delta = arrays.values[rows] - arrays.values[previous[rows]]
    beta = np.linalg.lstsq(delta[:, [1]], delta[:, 0], rcond=None)[0]
    residual = np.full(arrays.n_obs, np.nan)
    residual[rows] = delta[:, 0] - delta[:, 1] * beta[0]
    mine = slope_test(residual, previous, arrays.unit_of_row)
    own = xt.run_test("wooldridge", panel, "y", ["x"])
    assert mine is not None
    assert mine.statistic == pytest.approx(own.statistic, rel=1e-9)
    assert mine.pvalue == pytest.approx(own.pvalue, rel=1e-9)
    assert mine.n_units - 1 == own.df[1]


def test_the_functions_are_those_of_acf_by_unit_and_independent_errors_leave_minus_one_half() -> (
    None
):
    result = data.residual_acf(PANEL, "growth")
    levels = data.acf_by_unit(PANEL, "growth", max_lag=8)
    differences = data.acf_by_unit(PANEL, "D.growth", max_lag=8)
    np.testing.assert_allclose(result.levels.overall, levels.overall)
    np.testing.assert_allclose(result.differences.overall, differences.overall)
    assert abs(result.differences.overall[0] + 0.5) < 0.1  # growth is independent noise
    assert abs(result.test.slope + 0.5) < 0.1 and result.test.pvalue > 0.05
    frame = result.to_frame()
    assert frame.index.name == "lag" and len(frame) == 8
    assert frame["rho_diff"].iloc[0] == pytest.approx(differences.overall[0])


def test_autocorrelated_errors_are_found() -> None:
    result = data.residual_acf(ar_panel(0.8), "e")
    assert result.levels.overall[0] > 0.4
    assert result.test.pvalue < 0.01 and result.test.slope > -0.4
    assert data.residual_acf(ar_panel(0.8), "e", max_lag=3).levels.lags.tolist() == [1, 2, 3]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="max_lag"):
        data.residual_acf(PANEL, "growth", max_lag=0)
    with pytest.raises(VizError, match="max_lag"):
        data.residual_acf(PANEL, "growth", max_lag=99, lang="fr")
    single = xt.xtset(pd.DataFrame({"id": [1, 2, 3], "t": 1, "e": [1.0, 2.0, 3.0]}), "id", "t")
    with pytest.raises(VizError):
        data.residual_acf(single, "e")
