"""The computation behind ``acf_by_unit``: against ``pyxtpanel`` and pandas, and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.acf_by_unit import DEFAULT_SAMPLE, MAX_LAG

FULL = synthetic_panel(40, 12, seed=2)
PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.acf_by_unit(PANEL, "output").variable == "output"
    assert "acf_by_unit" in data.computation_names()


def test_the_overall_autocorrelation_is_that_of_pyxtpanel() -> None:
    for panel in (FULL, PANEL):  # a panel with holes too: the calendar is counted
        result = data.acf_by_unit(panel, "growth", max_lag=4)
        theirs = panel.autocorr("growth", lags=[1, 2, 3, 4]).to_frame()
        np.testing.assert_allclose(result.overall, theirs["rho"].to_numpy())
        assert result.n.tolist() == theirs["n"].tolist()


def test_the_autocorrelation_of_a_unit_is_the_classical_one_written_by_hand() -> None:
    # one unit: x = 1 2 3 4 5, mean 3, deviations -2 -1 0 1 2, sum of squares 10
    rows = [(1, t, float(t)) for t in range(1, 6)] + [
        (2, t, float([3, 1, 4, 1, 5][t - 1])) for t in range(1, 6)
    ]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    result = data.acf_by_unit(panel, "x", max_lag=2, sample=2)
    first = result.by_unit[0]
    assert first[0] == pytest.approx(4 / 10)  # (-1)(-2) + 0(-1) + 1 * 0 + 2 * 1 = 4
    assert first[1] == pytest.approx(-1 / 10)  # 0(-2) + 1(-1) + 2 * 0 = -1
    assert result.labels.tolist() == [1, 2]


def test_the_autocorrelation_of_each_unit_is_that_of_pandas_on_its_own_series() -> None:
    result = data.acf_by_unit(FULL, "growth", max_lag=3, sample=40)
    frame = FULL.frame.sort_values(["country", "year"])
    for row, label in list(enumerate(result.labels))[:5]:
        series = frame.loc[frame["country"] == label, "growth"].to_numpy()
        centred = series - series.mean()
        for k in (1, 2, 3):
            expected = np.sum(centred[k:] * centred[:-k]) / np.sum(centred**2)
            assert result.by_unit[row, k - 1] == pytest.approx(expected)


def test_the_band_is_the_limit_of_a_zero_autocorrelation() -> None:
    result = data.acf_by_unit(PANEL, "growth", max_lag=3)
    np.testing.assert_allclose(result.band, 1.959963984540054 / np.sqrt(result.n))
    assert result.lags.tolist() == [1, 2, 3] and result.to_frame().columns.tolist() == [
        "rho",
        "n",
        "band",
    ]


def test_a_sample_is_drawn_and_named_units_are_used() -> None:
    assert data.acf_by_unit(PANEL, "growth").by_unit.shape == (DEFAULT_SAMPLE, 8)
    named = data.acf_by_unit(PANEL, "growth", units=["C03", "C17"])
    assert named.labels.tolist() == ["C03", "C17"]


def test_a_time_window_uses_its_rows() -> None:
    narrow = data.acf_by_unit(PANEL, "growth", max_lag=2, time=(2000, 2005))
    assert narrow.n[0] < data.acf_by_unit(PANEL, "growth", max_lag=2).n[0]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match=rf"give a whole number of periods from 1 to {MAX_LAG}"):
        data.acf_by_unit(PANEL, "growth", max_lag=0)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes de 1 à 40"):
        data.acf_by_unit(PANEL, "growth", max_lag=99, lang="fr")
    cross = xt.xtset(pd.DataFrame({"id": range(5), "t": 1, "x": range(5)}), "id", "t")
    with pytest.raises(VizError, match="no pair of rows of the same unit"):
        data.acf_by_unit(cross, "x")
