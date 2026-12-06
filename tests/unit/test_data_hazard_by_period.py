"""The computation behind ``hazard_by_period``: written by hand, and against pyxtpanel."""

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
    """Five periods: a 1-4, b 2-5, c 1-3, d 1-2 and 4-5 (a hole at 3), e 3-4."""
    spans = {"a": [1, 2, 3, 4], "b": [2, 3, 4, 5], "c": [1, 2, 3], "d": [1, 2, 4, 5], "e": [3, 4]}
    rows = [(u, t, 1.0) for u, periods in spans.items() for t in periods]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.hazard_by_period(PANEL).n_initial > 0
    assert "hazard_by_period" in data.computation_names()


def test_the_counts_and_the_rates_are_written_by_hand() -> None:
    result = data.hazard_by_period(hand_panel())
    assert result.active.tolist() == [3, 4, 4, 4, 2]
    assert result.entries.tolist() == [3, 1, 1, 0, 0]  # the first period holds the initial units
    assert result.exits.tolist() == [0, 0, 1, 2, 2]  # d has a hole at 3: it is not an exit there
    np.testing.assert_allclose(result.entry_rate, [np.nan, 1 / 4, 1 / 4, 0, 0])
    np.testing.assert_allclose(result.exit_rate, [0, 0, 1 / 4, 1 / 2, np.nan])
    assert result.pooled_entry_rate == pytest.approx(2 / 14)
    assert result.pooled_exit_rate == pytest.approx(3 / 15)
    assert result.n_initial == 3


def test_the_numbers_are_those_of_the_attrition_table_of_pyxtpanel() -> None:
    result = data.hazard_by_period(PANEL)
    table = PANEL.attrition().by_period  # type: ignore[attr-defined]
    assert result.active.tolist() == table["active"].tolist()
    assert result.entries.tolist() == table["entries"].tolist()
    assert result.exits.tolist() == table["exits"].tolist()
    assert result.entries.sum() == result.exits.sum() == PANEL.n_units
    frame = result.to_frame()
    assert frame.columns.tolist() == [
        "position",
        "active",
        "entries",
        "exits",
        "entry_rate",
        "exit_rate",
    ]
    assert np.isnan(frame["entry_rate"].iloc[0]) and np.isnan(frame["exit_rate"].iloc[-1])


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="attrition"):
        data.hazard_by_period(PANEL.frame)
    with pytest.raises(VizError):
        data.hazard_by_period(PANEL.frame, lang="fr")
