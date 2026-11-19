"""The computation behind ``treatment_rollout``: by hand, and against a pivot of the frame."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data._events import NEVER

NAN = np.nan


def staggered() -> xt.PanelData:
    """A on at 3 and 4; B on at 2 only (off again at 3, absent at 4); C never; D on at 4."""
    rows = [
        ("A", 1, 0.0),
        ("A", 2, 0.0),
        ("A", 3, 1.0),
        ("A", 4, 1.0),
        ("B", 1, 0.0),
        ("B", 2, 1.0),
        ("B", 3, 0.0),
        ("C", 1, 0.0),
        ("C", 2, 0.0),
        ("D", 2, 0.0),
        ("D", 3, NAN),
        ("D", 4, 1.0),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.treatment_rollout(staggered(), "d").indicator == "d"
    assert "treatment_rollout" in data.computation_names()


def test_the_grid_is_written_by_hand_the_earliest_event_first_and_the_never_treated_last() -> None:
    result = data.treatment_rollout(staggered(), "d")
    # events (positions from 0): B 1, A 2, D 3, C never
    assert result.labels.tolist() == ["B", "A", "D", "C"]
    assert result.event.tolist() == [1, 2, 3, NEVER]
    expected = np.array(
        [
            [0.0, 1.0, 0.0, NAN],  # B
            [0.0, 0.0, 1.0, 1.0],  # A
            [NAN, 0.0, NAN, 1.0],  # D: a missing value is not a state
            [0.0, 0.0, NAN, NAN],  # C
        ]
    )
    np.testing.assert_array_equal(result.grid, expected)
    assert result.positions.tolist() == [0, 1, 2, 3] and result.n_units == 4


def test_the_counts_the_cohorts_and_the_share_treated() -> None:
    result = data.treatment_rollout(staggered(), "d")
    assert (result.n_treated, result.n_never) == (3, 1)
    assert result.cohorts.tolist() == [1, 2, 3]
    assert result.share_treated == pytest.approx(4 / 11)  # 4 treated cells among 11 observed


def test_in_the_order_of_the_panel_the_rows_keep_their_place() -> None:
    result = data.treatment_rollout(staggered(), "d", sort="unit")
    assert result.labels.tolist() == ["A", "B", "C", "D"]
    assert result.event.tolist() == [2, 1, NEVER, 3]
    np.testing.assert_array_equal(result.grid[0], [0.0, 0.0, 1.0, 1.0])


def test_a_time_window_keeps_the_events_of_the_whole_panel() -> None:
    result = data.treatment_rollout(staggered(), "d", time=(2, 2))
    # in period 2 all four units are present; B treated, the others not
    assert result.positions.tolist() == [1] and result.labels.tolist() == ["B", "A", "D", "C"]
    np.testing.assert_array_equal(result.grid[:, 0], [1.0, 0.0, 0.0, 0.0])
    assert result.event.tolist() == [1, 2, 3, NEVER]  # A is still known to be treated at 3
    late = data.treatment_rollout(staggered(), "d", time=(3, 4))
    # C has no row in periods 3-4 and is left out; B is observed in period 3 only
    assert late.labels.tolist() == ["B", "A", "D"] and late.n_never == 0
    assert late.positions.tolist() == [2, 3]
    np.testing.assert_array_equal(late.grid, [[0.0, NAN], [1.0, 1.0], [NAN, 1.0]])


def test_the_grid_is_the_pivot_of_the_indicator_of_the_frame() -> None:
    panel = synthetic_panel(25, 8, drop=0.15, seed=3)
    result = data.treatment_rollout(panel, "reform", sort="unit")
    pivot = panel.frame.pivot(index="country", columns="year", values="reform")
    np.testing.assert_allclose(result.grid, pivot.to_numpy(), equal_nan=True)
    assert result.labels.tolist() == pivot.index.tolist()
    # the event of each unit is its first treated year (in positions from the first year)
    first = panel.frame.loc[panel.frame["reform"] != 0].groupby("country")["year"].min()
    expected = (first.reindex(pivot.index) - 2000).fillna(NEVER).astype(int)  # a unit whose rows
    assert (
        result.event.tolist() == expected.tolist()
    )  # after the holes are all off is never treated
    assert NEVER in result.event.tolist()  # which does happen in this panel


def test_the_rows_in_the_order_of_the_event_are_a_permutation_of_those_of_the_panel() -> None:
    panel = synthetic_panel(25, 8, drop=0.15, seed=3)
    by_event = data.treatment_rollout(panel, "reform")
    by_unit = data.treatment_rollout(panel, "reform", sort="unit")
    assert sorted(by_event.labels.tolist()) == by_unit.labels.tolist()
    treated = by_event.event[by_event.event != NEVER]
    assert np.all(np.diff(treated) >= 0)  # the event never decreases down the map...
    assert by_event.event[len(treated) :].tolist() == [NEVER] * by_event.n_never  # ...never last


def test_the_frame_has_one_row_per_unit_and_one_column_per_position() -> None:
    frame = data.treatment_rollout(staggered(), "d").to_frame()
    assert frame.index.tolist() == ["B", "A", "D", "C"] and frame.columns.tolist() == [0, 1, 2, 3]
    assert frame.loc["A", 3] == 1.0


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give indicator="):
        data.treatment_rollout(staggered())
    with pytest.raises(VizError, match="donnez indicator="):
        data.treatment_rollout(staggered(), lang="fr")
    with pytest.raises(VizError, match="sort must be 'event' or 'unit'"):
        data.treatment_rollout(staggered(), "d", sort="name")  # type: ignore[arg-type]
    never = xt.xtset(
        pd.DataFrame({"id": ["A", "A", "B"], "t": [1, 2, 1], "d": [0.0, 0.0, 0.0]}), "id", "t"
    )
    with pytest.raises(VizError, match="no unit has an event"):
        data.treatment_rollout(never, "d")
