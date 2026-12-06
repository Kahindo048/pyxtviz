"""The computation behind ``entry_exit_cohorts``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """A in 1-4, B in 1-2, C in 2-4, D in 3-4, E in 3 only."""
    present = {"A": [1, 2, 3, 4], "B": [1, 2], "C": [2, 3, 4], "D": [3, 4], "E": [3]}
    rows = [(u, t, 1.0) for u, ts in present.items() for t in ts]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.entry_exit_cohorts(hand_panel()).n_units == 5
    assert "entry_exit_cohorts" in data.computation_names()


def test_the_cohorts_their_share_and_the_entries_and_exits_are_those_written_by_hand() -> None:
    result = data.entry_exit_cohorts(hand_panel())
    assert result.cohorts.tolist() == [0, 1, 2] and result.size.tolist() == [2, 1, 2]
    expected = np.array([[1, 1, 0.5, 0.5], [NAN, 1, 1, 1], [NAN, NAN, 1, 0.5]])
    np.testing.assert_allclose(result.share, expected)
    assert result.entries.tolist() == [0, 1, 2, 0]  # the two units of the first period are initial
    assert result.exits.tolist() == [0, 1, 1, 0]  # A, C and D are still there at the end
    assert result.n_initial == 2 and result.positions.tolist() == [0, 1, 2, 3]


def test_units_account_for_themselves() -> None:
    panel = synthetic_panel(60, 12, drop=0.25, seed=6)
    result = data.entry_exit_cohorts(panel)
    assert int(result.size.sum()) == result.n_units
    assert int(result.entries.sum()) + result.n_initial == result.n_units
    first = panel.frame.groupby("country")["year"].min() - 2000
    assert dict(zip(*np.unique(first, return_counts=True), strict=True)) == dict(
        zip(result.cohorts.tolist(), result.size.tolist(), strict=True)
    )
    last = panel.frame.groupby("country")["year"].max() - 2000
    assert int(result.exits.sum()) == int((last < result.positions[-1]).sum())


def test_a_time_window_makes_the_first_period_of_the_window_the_initial_one() -> None:
    result = data.entry_exit_cohorts(hand_panel(), time=(2, 4))
    assert result.positions.tolist() == [1, 2, 3] and result.n_initial == 3  # A, B, C
    assert result.cohorts.tolist() == [1, 2] and result.size.tolist() == [3, 2]


def test_the_frame_has_a_row_per_cohort() -> None:
    frame = data.entry_exit_cohorts(hand_panel()).to_frame()
    assert frame["size"].tolist() == [2, 1, 2] and frame.index.name == "entry"


def test_a_window_without_observation_is_refused_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.entry_exit_cohorts(hand_panel(), time=(50, 60))
    with pytest.raises(VizError, match="aucune observation dans la fenêtre"):
        data.entry_exit_cohorts(hand_panel(), time=(50, 60), lang="fr")
