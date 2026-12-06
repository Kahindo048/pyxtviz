"""The computation behind ``units_timeline``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.structure.units_timeline import DEFAULT_SAMPLE


def hand_panel() -> xt.PanelData:
    """A in 1-5, B in 1-2 and 4-5, C in 3-5, D in 2-3 and 5."""
    present = {"A": [1, 2, 3, 4, 5], "B": [1, 2, 4, 5], "C": [3, 4, 5], "D": [2, 3, 5]}
    rows = [(u, t, 1.0) for u, ts in present.items() for t in ts]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.units_timeline(hand_panel()).n_units == 4
    assert "units_timeline" in data.computation_names()


def test_the_runs_are_those_written_by_hand() -> None:
    result = data.units_timeline(hand_panel())
    # ordered by first period, then last, then label: A (0-4), B (0-4), D (1-4), C (2-4)
    assert list(result.labels) == ["A", "B", "D", "C"]
    assert result.first.tolist() == [0, 0, 1, 2] and result.last.tolist() == [4, 4, 4, 4]
    assert result.segment_row.tolist() == [0, 1, 1, 2, 2, 3]
    assert result.segment_start.tolist() == [0, 0, 3, 1, 4, 2]
    assert result.segment_length.tolist() == [5, 2, 2, 2, 1, 3]
    assert result.n_segments == 6


def test_the_runs_add_up_to_the_observations_of_the_units_drawn() -> None:
    panel = synthetic_panel(30, 12, drop=0.2, seed=3)
    result = data.units_timeline(panel)
    assert int(result.segment_length.sum()) == len(panel.frame)
    per_unit = panel.frame.groupby("country").size()
    by_row = pd.Series(result.segment_length).groupby(result.segment_row).sum()
    assert [per_unit[u] for u in result.labels] == by_row.tolist()


def test_a_large_panel_is_sampled_and_the_seed_makes_it_reproducible() -> None:
    panel = synthetic_panel(100, 6, seed=2)
    first = data.units_timeline(panel)
    assert first.n_units == DEFAULT_SAMPLE and first.selection.is_partial
    assert list(first.labels) == list(data.units_timeline(panel).labels)
    assert list(first.labels) != list(data.units_timeline(panel, seed=1).labels)
    assert data.units_timeline(panel, sample=7).n_units == 7


def test_units_named_are_drawn_and_a_window_cuts_the_runs() -> None:
    result = data.units_timeline(hand_panel(), units=["B", "C"], time=(2, 4))
    assert list(result.labels) == ["B", "C"]
    # B: periods 2 and 4 (position 1 and 3); C: 3 and 4 (positions 2 and 3)
    assert result.segment_start.tolist() == [1, 3, 2] and result.segment_length.tolist() == [
        1,
        1,
        2,
    ]


def test_the_frame_has_a_row_per_run() -> None:
    frame = data.units_timeline(hand_panel()).to_frame()
    assert frame.columns.tolist() == ["unit", "start", "length"] and len(frame) == 6


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.units_timeline(hand_panel(), time=(50, 60))
    with pytest.raises(VizError, match="not found in the panel"):
        data.units_timeline(hand_panel(), units=["Z"])
    with pytest.raises(VizError, match="ranks the units by the main variable"):
        data.units_timeline(hand_panel(), units="top")
    assert np.all(data.units_timeline(hand_panel(), seed=3).first >= 0)
