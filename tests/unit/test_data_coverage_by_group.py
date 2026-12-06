"""The computation behind ``coverage_by_group``: by hand, and against pandas."""

from __future__ import annotations

import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError


def hand_panel() -> xt.PanelData:
    """Units 1, 2 (group a) and 3, 4 (group b) over periods 1 to 4; 2 leaves, 4 enters late."""
    present = {1: [1, 2, 3, 4], 2: [1, 2], 3: [1, 2, 3, 4], 4: [3, 4]}
    group = {1: "a", 2: "a", 3: "b", 4: "b"}
    rows = [(u, t, group[u], 1.0) for u, ts in present.items() for t in ts]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.coverage_by_group(hand_panel(), by="g").by == "g"
    assert "coverage_by_group" in data.computation_names()


def test_the_units_observed_are_counted_by_hand() -> None:
    result = data.coverage_by_group(hand_panel(), by="g")
    assert result.labels == ("a", "b") and result.positions.tolist() == [0, 1, 2, 3]
    assert result.observed.tolist() == [[2, 2, 1, 1], [1, 1, 2, 2]]
    assert result.n_units.tolist() == [2, 2]
    assert result.share.tolist() == [[1.0, 1.0, 0.5, 0.5], [0.5, 0.5, 1.0, 1.0]]
    assert result.to_frame().columns.tolist() == ["a", "b"]


def test_the_counts_are_those_of_pandas() -> None:
    panel = synthetic_panel(40, 12, drop=0.2, seed=5)
    result = data.coverage_by_group(panel, by="region")
    frame = panel.frame
    expected = frame.groupby(["region", "year"])["country"].nunique().unstack(0)
    for index, name in enumerate(result.labels):
        got = pd.Series(result.observed[index], index=result.positions + 2000)
        pd.testing.assert_series_equal(
            got.astype("int64"),
            expected[name].astype("int64"),
            check_names=False,
            check_index_type=False,  # the year is int32 in the panel, int64 here: same values
        )


def test_a_time_window_counts_only_its_periods() -> None:
    result = data.coverage_by_group(hand_panel(), by="g", time=(3, 4))
    assert result.positions.tolist() == [2, 3] and result.observed.tolist() == [[1, 1], [2, 2]]
    assert result.n_units.tolist() == [1, 2]  # unit 2 is not observed in the window


def test_more_than_eight_groups_gather_the_lightest_in_the_last_one() -> None:
    rows = [(u, t, f"g{u:02d}", 1.0) for u in range(1, 13) for t in (1, 2) if u <= 4 or t == 1]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")
    result = data.coverage_by_group(panel, by="g")
    assert len(result.labels) == 9 and result.labels[-1] is None and result.pooled == 4
    assert int(result.n_units.sum()) == 12


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    panel = hand_panel()
    with pytest.raises(VizError, match="the option 'by' is required"):
        data.coverage_by_group(panel)
    with pytest.raises(VizError, match="l'option 'by' est obligatoire"):
        data.coverage_by_group(panel, lang="fr")
    moving = xt.xtset(
        pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "g": ["a", "b", "a", "a"]}), "id", "t"
    )
    with pytest.raises(VizError, match="must be constant within each unit"):
        data.coverage_by_group(moving, by="g")
