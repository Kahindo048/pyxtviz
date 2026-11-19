"""The computation behind ``corr_over_time``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.corr_over_time import MIN_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Period 1: y = x exactly (r = 1), period 2: y = -x (r = -1), period 3: 3 units only."""
    rows = [(u, 1, float(u), float(u)) for u in range(1, 7)]
    rows += [(u, 2, float(u), float(-u)) for u in range(1, 7)]
    rows += [(u, 3, float(u), float(u * u)) for u in range(1, 4)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.corr_over_time(PANEL, "income", "growth").x_name == "income"
    assert "corr_over_time" in data.computation_names()


def test_the_correlations_are_written_by_hand() -> None:
    result = data.corr_over_time(hand_panel(), "x", "y")
    assert result.positions.tolist() == [0, 1, 2] and result.n.tolist() == [6, 6, 3]
    assert result.r[0] == pytest.approx(1.0) and result.r[1] == pytest.approx(-1.0)
    assert np.isnan(result.r[2]) and np.isnan(result.low[2])  # fewer than MIN_UNITS units
    assert (result.low[0], result.high[0]) == (1.0, 1.0)  # no interval at the bound
    assert MIN_UNITS == 5


def test_the_correlations_and_the_overall_one_are_those_of_pandas() -> None:
    result = data.corr_over_time(PANEL, "income", "growth")
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    expected = frame.groupby("year").apply(
        lambda g: g["income"].corr(g["growth"]), include_groups=False
    )
    np.testing.assert_allclose(result.r, expected.to_numpy())
    assert result.overall == pytest.approx(frame["income"].corr(frame["growth"]))
    assert result.n.tolist() == frame.groupby("year").size().tolist()


def test_the_interval_is_the_one_of_fishers_transformation() -> None:
    result = data.corr_over_time(PANEL, "income", "growth", level=0.9)
    z = 1.6448536269514722  # the 95th percentile of the normal: 90 % coverage
    for r, low, high, n in zip(result.r, result.low, result.high, result.n, strict=True):
        half = z / np.sqrt(n - 3)
        assert low == pytest.approx(np.tanh(np.arctanh(r) - half))
        assert high == pytest.approx(np.tanh(np.arctanh(r) + half))
        assert low < r < high


def test_a_wider_level_gives_wider_intervals() -> None:
    narrow = data.corr_over_time(PANEL, "income", "growth", level=0.8)
    wide = data.corr_over_time(PANEL, "income", "growth", level=0.99)
    assert ((wide.high - wide.low) > (narrow.high - narrow.low)).all()


def test_a_time_window_keeps_its_periods() -> None:
    result = data.corr_over_time(PANEL, "income", "growth", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5] and result.to_frame().shape == (3, 4)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        data.corr_over_time(PANEL, "income", "growth", level=1.5)
    with pytest.raises(VizError, match="level doit être un nombre strictement entre 0 et 1"):
        data.corr_over_time(PANEL, "income", "growth", level=0, lang="fr")
    few = xt.xtset(
        pd.DataFrame({"id": [1, 2, 3], "t": 1, "x": [1.0, 2, 3], "y": [1.0, 2, 4]}), "id", "t"
    )
    with pytest.raises(VizError, match="no period has 5 units with both 'x' and 'y'"):
        data.corr_over_time(few, "x", "y")
