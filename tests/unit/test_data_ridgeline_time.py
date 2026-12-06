"""The computation behind ``ridgeline_time``: against ``scipy`` and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.stats import gaussian_kde

from _compat import integral
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data._density import silverman
from pyxtviz.data.distributions.ridgeline_time import MAX_RIDGES, MIN_OBS

PANEL = synthetic_panel(60, 10, drop=0.1, seed=4)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.ridgeline_time(PANEL, "growth").variable == "growth"
    assert "ridgeline_time" in data.computation_names()


def test_each_ridge_is_the_density_of_the_values_of_its_period() -> None:
    result = data.ridgeline_time(PANEL, "growth")
    assert result.positions.tolist() == list(range(10)) and result.n_sparse == 0
    by_year = PANEL.frame.groupby("year")["growth"]
    for row, year in enumerate(range(2000, 2010)):
        values = by_year.get_group(year).to_numpy()
        assert result.n_obs[row] == values.size
        assert result.median[row] == pytest.approx(np.median(values))
        theirs = gaussian_kde(values, bw_method=result.bandwidth / values.std(ddof=1))(result.grid)
        assert np.abs(result.density[row] - theirs).max() < 0.01 * theirs.max() + 0.005
        assert integral(result.density[row], result.grid) == pytest.approx(1.0, abs=0.02)


def test_one_bandwidth_serves_every_period() -> None:
    result = data.ridgeline_time(PANEL, "growth")
    pooled = PANEL.frame["growth"].dropna().to_numpy()
    assert result.bandwidth == pytest.approx(silverman(pooled))


def test_many_periods_are_thinned_evenly_and_sparse_ones_are_counted() -> None:
    rng = np.random.default_rng(0)
    n_units, n_periods = 8, 40
    frame = pd.DataFrame(
        {
            "id": np.repeat(range(n_units), n_periods),
            "t": np.tile(range(n_periods), n_units),
            "x": rng.normal(size=n_units * n_periods),
        }
    )
    frame = frame[~((frame["t"] == 5) & (frame["id"] >= 3))]  # period 5 keeps 3 values
    result = data.ridgeline_time(xt.xtset(frame, "id", "t"), "x")
    assert result.positions.size == MAX_RIDGES and result.n_sparse == 1
    assert result.n_periods == n_periods - 1 and 5 not in result.positions.tolist()
    assert result.positions[0] == 0 and result.positions[-1] == n_periods - 1
    assert np.all(np.diff(result.positions) > 0) and MIN_OBS == 5


def test_a_time_window_keeps_the_periods_asked() -> None:
    result = data.ridgeline_time(PANEL, "growth", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5]
    assert result.to_frame().shape == (3, result.grid.size)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    few = xt.xtset(
        pd.DataFrame({"id": [1, 2, 3, 4], "t": [1, 1, 2, 2], "x": [1.0, 2.0, 3.0, 4.0]}), "id", "t"
    )
    with pytest.raises(VizError, match="no period has 5 values"):
        data.ridgeline_time(few, "x")
    with pytest.raises(VizError, match="aucune période n'a 5 valeurs"):
        data.ridgeline_time(few, "x", lang="fr")
