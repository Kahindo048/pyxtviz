"""The computation behind ``spells_gantt``: by hand, and against ``spells`` of pyxtpanel."""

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
    """Three units, 8 periods; ``s`` is a state with values 0 and 1 (a hole in b, c always 0)."""
    states = {
        "a": [0, 1, 1, 0, 0, 1, 1, 1],
        "b": [1, 1, None, 1, 0, 0, 0, 0],
        "c": [0, 0, 0, 0, 0, 0, 0, 0],
    }
    rows = [(u, t + 1, v) for u, vals in states.items() for t, v in enumerate(vals)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "s"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.spells_gantt(PANEL, "reform").variable == "reform"
    assert "spells_gantt" in data.computation_names()


def test_the_spells_of_the_state_are_written_by_hand() -> None:
    result = data.spells_gantt(hand_panel(), "s")
    assert result.state == 1.0 and result.automatic_state
    assert result.labels.tolist() == ["b", "a", "c"]  # first period in the state: 1, 2, never
    # b: periods 1-2 then 4 (a missing value cuts the spell); a: 2-3 then 6-8
    assert result.spell_row.tolist() == [0, 0, 1, 1]
    assert result.spell_start.tolist() == [0, 3, 1, 5]
    assert result.spell_length.tolist() == [2, 1, 2, 3]
    assert result.spell_open_start.tolist() == [True, False, False, False]
    assert result.spell_open_end.tolist() == [False, False, False, True]
    assert result.periods.tolist() == [3, 5, 0]
    assert result.n_spells == 4 and result.n_units_in_state == 2
    assert result.n_spells_total == 4 and result.n_units_total == 2


def test_the_state_can_be_chosen_and_the_rows_sorted_by_time_or_by_unit() -> None:
    zero = data.spells_gantt(hand_panel(), "s", state=0, sort="time")
    assert zero.state == 0.0 and not zero.automatic_state
    assert zero.labels.tolist() == ["c", "b", "a"] and zero.periods.tolist() == [8, 4, 3]
    by_unit = data.spells_gantt(hand_panel(), "s", sort="unit")
    assert by_unit.labels.tolist() == ["a", "b", "c"]
    assert by_unit.to_frame()["unit"].tolist() == ["a", "a", "b", "b"]


def test_the_spells_are_those_of_pyxtpanel() -> None:
    result = data.spells_gantt(PANEL, "regime", state=2, sample=60)
    table = PANEL.spells("regime").spells  # type: ignore[attr-defined]
    table = table[table["state"] == 2]
    assert result.n_spells == len(table) == result.n_spells_total
    assert result.spell_length.sum() == table["length"].sum()
    mine = pd.DataFrame(
        {
            "unit": result.labels[result.spell_row],
            "start": result.spell_start + int(PANEL.frame["year"].min()),
            "length": result.spell_length,
        }
    ).sort_values(["unit", "start"], ignore_index=True)
    theirs = table[["unit", "start", "length"]].sort_values(["unit", "start"], ignore_index=True)
    pd.testing.assert_frame_equal(mine, theirs, check_dtype=False)


def test_only_the_units_drawn_have_rows() -> None:
    result = data.spells_gantt(PANEL, "reform", sample=10, seed=3)
    assert result.n_units == 10 and result.selection.n_total == 60
    assert set(result.labels) == set(result.selection.labels)
    assert result.spell_row.max() < 10 and result.n_spells_total > result.n_spells
    chosen = data.spells_gantt(PANEL, "reform", units=["C03", "C04"])
    assert sorted(chosen.labels.tolist()) == ["C03", "C04"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be"):
        data.spells_gantt(PANEL, "reform", sort="length")
    with pytest.raises(VizError, match="doit valoir"):
        data.spells_gantt(PANEL, "reform", sort="length", lang="fr")
    with pytest.raises(VizError, match="spells need a discrete state"):
        data.spells_gantt(PANEL, "income")
    with pytest.raises(VizError, match="not a value of 'reform'; its values are 0, 1"):
        data.spells_gantt(PANEL, "reform", state=5)
    with pytest.raises(VizError, match="never 1 in the units drawn"):
        data.spells_gantt(hand_panel(), "s", units=["c"])
    assert np.isfinite(data.spells_gantt(PANEL, "reform").state)
