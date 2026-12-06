"""The computation behind ``pretrend_check``: written by hand on four units."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Periods 1 to 6; a and b are treated in period 4, d in period 6, c never."""
    values = {
        "a": ([10, 12, 14, 20, 30, 40], 4),
        "b": ([0, 2, 4, 6, 8, 10], 4),
        "c": ([100, 101, 102, 103, 104, 105], None),
        "d": ([50, 52, 54, 56, 58, 60], 6),
    }
    rows = []
    for unit, (series, when) in values.items():
        for t, x in enumerate(series, start=1):
            rows.append((unit, t, 0 if when is None else int(t >= when), float(x)))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.pretrend_check(PANEL, "growth", indicator="reform").variable == "growth"
    assert "pretrend_check" in data.computation_names()


def test_the_pooled_means_the_gap_and_its_slope_are_written_by_hand() -> None:
    result = data.pretrend_check(hand_panel(), "x", indicator="d", window=(-2, 1))
    assert result.steps.tolist() == [-2, -1, 0, 1]
    # cohort of period 4: treated a, b (shifted by 13 and 3), controls c and d ; cohort of 6:
    # treated d, control c (the step 1 is after the last period)
    np.testing.assert_allclose(result.treated_mean, [-1.0, 1.0, 13 / 3, 11.0])
    assert result.treated_count.tolist() == [3, 3, 3, 2]
    np.testing.assert_allclose(result.control_mean, [-2 / 3, 2 / 3, 2.0, 3.75])
    assert result.control_count.tolist() == [3, 3, 3, 2]
    np.testing.assert_allclose(result.gap, [-1 / 3, 1 / 3, 7 / 3, 7.25])
    assert result.slope == pytest.approx(2 / 3)
    assert (result.n_treated, result.n_control, result.n_cohorts) == (3, 2, 2)
    assert (result.n_skipped, result.n_dropped) == (0, 0)


def test_a_cohort_with_no_control_is_skipped_and_counted() -> None:
    frame = hand_panel().frame
    only_treated = frame[frame["id"] != "c"]  # d is treated in 6: nothing is left to compare with
    result = data.pretrend_check(
        xt.xtset(only_treated, "id", "t"), "x", indicator="d", window=(-2, 1)
    )
    assert result.n_cohorts == 1 and result.n_skipped == 1  # the last cohort has no control
    assert result.n_control == 1 and result.n_treated == 2


def test_a_treated_unit_with_nothing_before_its_event_is_counted_and_left_out() -> None:
    frame = hand_panel().frame
    cut = frame[~((frame["id"] == "b") & (frame["t"] <= 3))]
    result = data.pretrend_check(xt.xtset(cut, "id", "t"), "x", indicator="d", window=(-2, 1))
    assert result.n_dropped == 1 and result.n_treated == 2  # b is out, a and d remain
    assert result.treated_count.tolist() == [2, 2, 2, 1]


def test_the_event_can_be_given_as_a_column_of_periods() -> None:
    frame = hand_panel().frame.copy()
    frame["when"] = frame["id"].map({"a": 4.0, "b": 4.0, "d": 6.0})
    by_period = data.pretrend_check(
        xt.xtset(frame, "id", "t"), "x", event_period="when", window=(-2, 1)
    )
    by_indicator = data.pretrend_check(hand_panel(), "x", indicator="d", window=(-2, 1))
    np.testing.assert_allclose(by_period.gap, by_indicator.gap)
    assert by_period.event == "when"


def test_the_frame_has_one_row_per_step() -> None:
    frame = data.pretrend_check(hand_panel(), "x", indicator="d", window=(-2, 1)).to_frame()
    assert frame.index.tolist() == [-2, -1, 0, 1] and frame.index.name == "step"
    assert frame.columns.tolist() == ["treated", "control", "gap", "treated_count", "control_count"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="start before the event"):
        data.pretrend_check(PANEL, "growth", indicator="reform", window=(0, 3))
    with pytest.raises(VizError, match="doit commencer avant"):
        data.pretrend_check(PANEL, "growth", indicator="reform", window=(0, 3), lang="fr")
    with pytest.raises(VizError, match="window must be"):
        data.pretrend_check(PANEL, "growth", indicator="reform", window=(-2, -1))
    with pytest.raises(VizError, match="exactly one"):
        data.pretrend_check(PANEL, "growth")
    frame = hand_panel().frame
    one_cohort = frame[frame["id"].isin(["a", "b"])]  # both treated in period 4, nobody to compare
    with pytest.raises(VizError, match="nothing to compare"):
        data.pretrend_check(xt.xtset(one_cohort, "id", "t"), "x", indicator="d")
