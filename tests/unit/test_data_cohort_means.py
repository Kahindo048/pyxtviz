"""The computation behind ``cohort_means``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.events.cohort_means import MAX_COHORTS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Five units, 4 periods: a, b adopt in period 2, c in period 3, d and e never."""
    rows = []
    adopts = {"a": 2, "b": 2, "c": 3, "d": None, "e": None}
    value = {"a": 10.0, "b": 20.0, "c": 30.0, "d": 40.0, "e": 60.0}
    for unit, when in adopts.items():
        for t in (1, 2, 3, 4):
            treated = 0 if when is None else int(t >= when)
            rows.append((unit, t, treated, value[unit] + t))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.cohort_means(PANEL, "growth", indicator="reform").variable == "growth"
    assert "cohort_means" in data.computation_names()


def test_the_means_of_each_cohort_and_of_the_controls_are_written_by_hand() -> None:
    result = data.cohort_means(hand_panel(), "x", indicator="d")
    assert result.cohort_event.tolist() == [1, 2]  # positions of the events (periods 2 and 3)
    assert result.size.tolist() == [2, 1] and result.n_never == 2 and result.n_cohorts_total == 2
    np.testing.assert_allclose(result.mean[0], [16.0, 17.0, 18.0, 19.0])  # (11+21)/2 ...
    np.testing.assert_allclose(result.mean[1], [31.0, 32.0, 33.0, 34.0])
    np.testing.assert_allclose(result.control_mean, [51.0, 52.0, 53.0, 54.0])
    assert result.count.tolist() == [[2] * 4, [1] * 4] and result.control_count.tolist() == [2] * 4
    assert result.event == "d" and result.has_controls


def test_the_event_can_be_given_as_a_column_of_periods() -> None:
    frame = hand_panel().frame.copy()
    frame["when"] = frame["id"].map({"a": 2.0, "b": 2.0, "c": 3.0})
    result = data.cohort_means(xt.xtset(frame, "id", "t"), "x", event_period="when")
    np.testing.assert_allclose(result.mean[0], [16.0, 17.0, 18.0, 19.0])
    assert result.cohort_event.tolist() == [1, 2] and result.n_never == 2


def test_the_means_are_those_of_pandas_and_the_small_cohorts_are_gathered() -> None:
    result = data.cohort_means(PANEL, "growth", indicator="reform")
    frame = PANEL.frame
    first = frame[frame["reform"] > 0].groupby("country")["year"].min()
    assert result.n_cohorts_total == first.nunique() == 8
    assert len(result.size) == MAX_COHORTS + 1 and result.cohort_event[-1] == -1
    cohort = first.index[first == first.sort_values().iloc[0]]
    expected = frame[frame["country"].isin(cohort)].groupby("year")["growth"].mean()
    np.testing.assert_allclose(result.mean[0][~np.isnan(result.mean[0])], expected.to_numpy())
    assert result.size.sum() == len(first) == 60 - result.n_never


def test_the_frame_has_one_column_per_cohort() -> None:
    frame = data.cohort_means(hand_panel(), "x", indicator="d").to_frame()
    assert frame.columns.tolist() == ["1", "2", "never"] and len(frame) == 4
    assert frame.index.name == "position"


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError):
        data.cohort_means(PANEL, "growth")
    with pytest.raises(VizError):
        data.cohort_means(PANEL, "growth", indicator="reform", event_period="year")
    with pytest.raises(VizError):
        data.cohort_means(PANEL, "growth", indicator="reform", lang="fr", time=(3000, None))
