"""The computation behind ``balance_pre_post``: written by hand on four units."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)

#: x of each unit in the periods 1 to 5; a and b are treated in 3, d in 5, c never.
X = {
    "a": [0, 10, 20, 0, 0],
    "b": [0, 14, 30, 0, 0],
    "c": [0, 12, 12, 16, 20],
    "d": [0, 8, 8, 4, 6],
}
EVENT = {"a": 3, "b": 3, "c": None, "d": 5}


def hand_panel() -> xt.PanelData:
    rows = []
    for unit, series in X.items():
        for t, x in enumerate(series, start=1):
            when = EVENT[unit]
            rows.append((unit, t, 0 if when is None else int(t >= when), float(x), 1.0))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "x", "y"]), "id", "t")


def smd(treated: list[float], controls: list[float]) -> float:
    t, c = np.array(treated), np.array(controls)
    return float((t.mean() - c.mean()) / np.sqrt((t.var(ddof=1) + c.var(ddof=1)) / 2))


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    result = data.balance_pre_post(PANEL, ["growth", "income"], indicator="reform")
    assert result.names and "balance_pre_post" in data.computation_names()


def test_the_differences_are_written_by_hand_from_the_pooled_unit_means() -> None:
    result = data.balance_pre_post(hand_panel(), ["x"], indicator="d", window=1)
    # cohort of 3: treated a, b ; controls c, d.  cohort of 5: treated d ; control c.
    before = smd([10, 14, 4], [12, 8, 16])
    after = smd([20, 30, 6], [12, 8, 20])
    np.testing.assert_allclose(result.smd[:, 0], [before, after])
    np.testing.assert_allclose(result.mean[0, :, 0], [28 / 3, 12.0])
    np.testing.assert_allclose(result.mean[1, :, 0], [56 / 3, 40 / 3])
    np.testing.assert_allclose(result.sd[0, 1, 0], np.std([12, 8, 16], ddof=1))
    assert result.count[:, :, 0].tolist() == [[3, 3], [3, 3]]
    assert (result.n_cohorts, result.n_skipped, result.n_treated, result.n_control) == (2, 0, 3, 2)
    assert result.window == 1 and result.event == "d" and not result.automatic


def test_a_covariate_with_no_spread_has_no_difference_and_comes_last() -> None:
    result = data.balance_pre_post(hand_panel(), ["y", "x"], indicator="d", window=1)
    assert result.names == ("x", "y")
    assert np.isnan(result.smd[:, 1]).all() and np.isfinite(result.smd[:, 0]).all()
    assert result.n_balanced_before == 0


def test_the_covariates_are_ordered_by_the_difference_before_the_event() -> None:
    result = data.balance_pre_post(PANEL, ["growth", "income", "wage", "trade"], indicator="reform")
    before = np.abs(result.smd[0])
    assert (np.diff(before) <= 1e-12).all()
    frame = result.to_frame()
    assert frame.index.name == "variable" and frame.index.tolist() == list(result.names)
    assert frame["smd_pre"].tolist() == result.smd[0].tolist()


def test_a_cohort_with_no_control_is_skipped_and_counted() -> None:
    frame = hand_panel().frame
    without_c = frame[frame["id"] != "c"]
    result = data.balance_pre_post(xt.xtset(without_c, "id", "t"), ["x"], indicator="d", window=1)
    assert (result.n_cohorts, result.n_skipped) == (1, 1) and result.n_control == 1
    assert np.isnan(result.smd).all()  # one control only: no spread to divide by
    assert result.count[0, :, 0].tolist() == [2, 1]  # a, b against d


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="window must be"):
        data.balance_pre_post(PANEL, ["growth"], indicator="reform", window=0)
    with pytest.raises(VizError, match="window doit"):
        data.balance_pre_post(PANEL, ["growth"], indicator="reform", window=0, lang="fr")
    with pytest.raises(VizError, match="threshold must be"):
        data.balance_pre_post(PANEL, ["growth"], indicator="reform", threshold=-1)
    with pytest.raises(VizError, match="exactly one"):
        data.balance_pre_post(PANEL, ["growth"])
    frame = hand_panel().frame
    only = frame[frame["id"].isin(["a", "b"])]
    with pytest.raises(VizError, match="nothing to compare"):
        data.balance_pre_post(xt.xtset(only, "id", "t"), ["x"], indicator="d", window=1)
