"""The computation behind ``missing_pattern``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.structure.missing_pattern import MAX_PATTERNS

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """Ten rows: a is missing 2 times, b 3 times, c never; a and b together once."""
    rows = [
        (1, 1, 1.0, 1.0, 1.0),
        (1, 2, NAN, 2.0, 2.0),
        (1, 3, NAN, NAN, 3.0),
        (2, 1, 4.0, NAN, 4.0),
        (2, 2, 5.0, 5.0, 5.0),
        (2, 3, 6.0, NAN, 6.0),
        (3, 1, 7.0, 7.0, 7.0),
        (3, 2, 8.0, 8.0, 8.0),
        (3, 3, 9.0, 9.0, 9.0),
        (4, 1, 1.0, 1.0, 1.0),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "a", "b", "c"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.missing_pattern(hand_panel(), ["a", "b"]).names
    assert "missing_pattern" in data.computation_names()


def test_the_patterns_and_their_counts_are_those_written_by_hand() -> None:
    result = data.missing_pattern(hand_panel(), ["a", "b", "c"])
    assert result.names == ("b", "a")  # b is missing 3 times, a twice; c never
    assert result.complete_variables == ("c",)
    assert result.n_missing.tolist() == [3, 2] and result.n_rows == 10
    # patterns are (b, a): only b (twice), only a (once), both (once)
    assert result.patterns.tolist() == [[True, False], [False, True], [True, True]]
    assert result.counts.tolist() == [2, 1, 1]
    assert result.n_complete == 6 and result.n_other == 0 and result.n_other_patterns == 0
    assert int(result.counts.sum()) + result.n_complete == result.n_rows


def test_the_counts_are_those_of_pandas() -> None:
    panel = synthetic_panel(40, 12, drop=0.1, seed=3)
    result = data.missing_pattern(panel, ["growth", "income", "wage", "trade"])
    frame = panel.frame[list(result.names)].isna()
    counted = frame[frame.any(axis=1)].value_counts()
    expected = {tuple(bool(v) for v in key): int(n) for key, n in counted.items()}
    got = {
        tuple(bool(v) for v in row): int(n)
        for row, n in zip(result.patterns, result.counts, strict=True)
    }
    assert got == expected
    assert result.n_complete == int((~frame.any(axis=1)).sum())
    assert list(result.n_missing) == [int(frame[name].sum()) for name in result.names]


def test_the_frame_has_a_row_per_pattern_with_its_count() -> None:
    frame = data.missing_pattern(hand_panel(), ["a", "b", "c"]).to_frame()
    assert frame.columns.tolist() == ["b", "a", "rows"] and frame["rows"].tolist() == [2, 1, 1]


def test_a_panel_with_nothing_missing_has_no_pattern() -> None:
    result = data.missing_pattern(hand_panel(), ["c"])
    assert not result.any_missing and result.counts.size == 0 and result.n_complete == 10
    assert result.complete_variables == ("c",)


def test_the_rarest_patterns_beyond_the_limit_are_only_counted() -> None:
    rng = np.random.default_rng(0)
    k, n = 6, 600  # 63 possible patterns: far more than the limit
    values = np.where(rng.random((n, k)) < 0.4, np.nan, 1.0)
    frame = pd.DataFrame(values, columns=list("abcdef"))
    frame["id"], frame["t"] = np.arange(n), 1
    result = data.missing_pattern(xt.xtset(frame, "id", "t"), list("abcdef"))
    assert result.counts.size == MAX_PATTERNS and result.n_other_patterns > 0
    assert int(result.counts.sum()) + result.n_other + result.n_complete == n
    assert np.all(np.diff(result.counts) <= 0)  # the most frequent first


def test_a_time_window_keeps_the_rows_of_those_periods() -> None:
    result = data.missing_pattern(hand_panel(), ["a", "b", "c"], time=(1, 1))
    assert result.n_rows == 4 and result.n_complete == 3 and result.counts.tolist() == [1]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.missing_pattern(hand_panel(), ["a"], time=(50, 60))
    with pytest.raises(VizError, match="aucune observation dans la fenêtre"):
        data.missing_pattern(hand_panel(), ["a"], time=(50, 60), lang="fr")
