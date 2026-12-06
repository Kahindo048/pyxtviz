"""The computation behind ``event_coverage``: by hand, and against pandas."""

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
    """Periods 1 to 6; a (event 3) observed 1-6, b (event 4) 2-6, c (event 3) 1-4, d never."""
    spans = {"a": (1, 6, 3), "b": (2, 6, 4), "c": (1, 4, 3), "d": (1, 6, None)}
    rows = []
    for unit, (first, last, when) in spans.items():
        for t in range(first, last + 1):
            rows.append((unit, t, 0 if when is None else int(t >= when)))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.event_coverage(PANEL, indicator="reform").event == "reform"
    assert "event_coverage" in data.computation_names()


def test_the_counts_the_shares_and_the_window_are_written_by_hand() -> None:
    result = data.event_coverage(hand_panel(), indicator="d")
    # steps: a -2..3, b -2..2, c -2..1 ; d is never treated
    assert result.steps.tolist() == [-2, -1, 0, 1, 2, 3]
    assert result.count.tolist() == [3, 3, 3, 3, 2, 1]
    np.testing.assert_allclose(result.share, [1, 1, 1, 1, 2 / 3, 1 / 3])
    assert result.window == (-2, 1) and result.n_complete == 3
    assert (result.n_treated, result.n_never, result.required) == (3, 1, 1.0)


def test_a_lower_requirement_widens_the_window() -> None:
    result = data.event_coverage(hand_panel(), indicator="d", required=0.6)
    assert result.window == (-2, 2) and result.n_complete == 2  # a and b are observed at -2..2
    assert data.event_coverage(hand_panel(), indicator="d", required=0.3).window == (-2, 3)


def test_the_window_through_the_event_is_chosen_even_when_another_run_is_longer() -> None:
    frame = hand_panel().frame
    holes = frame[~((frame["id"] == "a") & (frame["t"] == 2))]  # a misses step -1
    result = data.event_coverage(xt.xtset(holes, "id", "t"), indicator="d")
    assert result.window == (0, 1) and result.n_complete == 3
    assert result.steps.tolist()[1] == -1 and result.count.tolist()[1] == 2


def _by_period(spans: dict[str, tuple[int, int]]) -> xt.PanelData:
    """Units observed over ``spans``, all with their event in period 3 (a column of periods)."""
    rows = [(u, t, 3.0) for u, (first, last) in spans.items() for t in range(first, last + 1)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "when"]), "id", "t")


def test_no_window_when_no_step_is_observed_for_every_unit() -> None:
    result = data.event_coverage(_by_period({"a": (1, 2), "b": (3, 4)}), event_period="when")
    assert result.steps.tolist() == [-2, -1, 0, 1] and result.share.tolist() == [0.5] * 4
    assert result.window is None and result.n_complete == 0
    assert data.event_coverage(
        _by_period({"a": (1, 2), "b": (3, 4)}), event_period="when", required=0.5
    ).window == (-2, 1)


def test_with_no_run_through_the_event_the_earliest_of_the_longest_runs_is_chosen() -> None:
    # nobody is observed at the event: the steps -2, -1 and 1, 2 are two runs of the same length
    spans = {"a": (1, 2), "b": (1, 2), "c": (4, 5), "d": (4, 5)}
    result = data.event_coverage(_by_period(spans), event_period="when", required=0.5)
    assert result.share.tolist() == [0.5, 0.5, 0.0, 0.5, 0.5]
    assert result.window == (-2, -1) and result.n_complete == 2


def test_the_counts_are_those_of_pandas() -> None:
    result = data.event_coverage(PANEL, indicator="reform")
    frame = PANEL.frame
    first = frame[frame["reform"] > 0].groupby("country")["year"].min()
    step = frame["year"] - frame["country"].map(first)
    expected = step.dropna().astype(int).value_counts().sort_index()
    assert result.steps.tolist() == expected.index.tolist()
    assert result.count.tolist() == expected.tolist()
    assert result.n_treated == len(first) and result.share.max() == pytest.approx(1.0)
    assert result.to_frame().index.name == "step"


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="required must be"):
        data.event_coverage(PANEL, indicator="reform", required=0)
    with pytest.raises(VizError, match="required doit"):
        data.event_coverage(PANEL, indicator="reform", required=1.5, lang="fr")
    with pytest.raises(VizError, match="exactly one"):
        data.event_coverage(PANEL)
