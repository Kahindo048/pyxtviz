"""The computation behind ``duration_hist``: by hand on five units, and against pyxtpanel."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)

NAN = float("nan")


def hand_panel() -> xt.PanelData:
    """Six periods; the spells of the state 1 are listed in the comments of the tests."""
    states = {
        "a": [0, 1, 1, 0, 1, 1],
        "b": [1, 1, 1, 0, 0, 0],
        "c": [0, 1, 0, 0, 1, 0],
        "d": [0, 0, 1, 1, 1, 1],
        "e": [1, NAN, 1, 1, 0, 0],
    }
    rows = [(u, t + 1, v) for u, vals in states.items() for t, v in enumerate(vals)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "s"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.duration_hist(PANEL, "regime").variable == "regime"
    assert "duration_hist" in data.computation_names()


def test_the_histogram_is_written_by_hand() -> None:
    result = data.duration_hist(hand_panel(), "s")
    # state 1: a (2, complete) (2, cut at the end) ; b (3, cut at the start) ; c (1) (1) ; d (4, cut
    # at the end) ; e (1, cut at the start, ends at a gap) (2, starts after a gap)
    assert result.state == 1.0 and result.automatic_state and result.bin_width == 1
    assert result.bin_start.tolist() == [1, 2, 3, 4]
    assert result.complete.tolist() == [2, 2, 0, 0] and result.cut.tolist() == [1, 1, 1, 1]
    assert (result.n_spells, result.n_complete, result.n_cut, result.n_cut_start) == (8, 4, 2, 2)
    assert result.mean_complete == pytest.approx(1.5)


def test_the_survival_is_the_kaplan_meier_estimate_written_by_hand() -> None:
    result = data.duration_hist(hand_panel(), "s")
    # six spells with an observed start: lengths 2e 2c 1e 1e 4c 2e (e = ended, c = cut at the end)
    assert result.times.tolist() == [1, 2, 3, 4]
    assert result.at_risk.tolist() == [6, 4, 1, 1]
    assert result.ended.tolist() == [2, 2, 0, 0] and result.censored.tolist() == [0, 1, 0, 1]
    np.testing.assert_allclose(result.survival, [2 / 3, 1 / 3, 1 / 3, 1 / 3])
    assert result.median == 2.0
    assert result.to_frame().index.name == "length"


def test_the_other_state_can_be_chosen_and_a_curve_that_stays_high_has_no_median() -> None:
    zero = data.duration_hist(hand_panel(), "s", state=0)
    assert zero.state == 0.0 and not zero.automatic_state
    rows = [("a", t, 1.0) for t in range(1, 5)] + [("b", t, float(t > 1)) for t in range(1, 5)]
    stays = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "s"]), "id", "t")
    result = data.duration_hist(stays, "s")  # a is cut at both ends, b starts and is cut at the end
    assert result.n_spells == 2 and result.n_cut_start == 1 and result.n_complete == 0
    assert result.times.tolist() == [1, 2, 3]  # no spell with an observed start is longer
    assert result.at_risk.tolist() == [1, 1, 1] and result.censored.tolist() == [0, 0, 1]
    assert result.survival.tolist() == [1.0, 1.0, 1.0] and np.isnan(result.median)


def test_the_numbers_are_those_of_pyxtpanel() -> None:
    result = data.duration_hist(PANEL, "regime", state=2)
    table = PANEL.spells("regime").spells  # type: ignore[attr-defined]
    table = table[table["state"] == 2]
    assert result.n_spells == len(table)
    assert int((result.complete + result.cut).sum()) == len(table)
    assert result.n_complete == int((~table["open_start"] & ~table["open_end"]).sum())
    assert result.n_cut == int(table["open_end"].sum())
    assert result.n_cut_start == int(table["open_start"].sum())
    lengths = table.loc[~table["open_start"] & ~table["open_end"], "length"]
    assert result.mean_complete == pytest.approx(lengths.mean())
    tracked = table[~table["open_start"]]["length"].to_numpy()
    assert result.at_risk[0] == len(tracked) and result.at_risk[1] == (tracked >= 2).sum()


def test_long_spells_are_counted_in_bins_of_several_lengths() -> None:
    rows = [("a", t, 1.0 if t <= 100 else 0.0) for t in range(1, 121)]
    rows += [("b", t, 0.0 if t <= 10 else 1.0) for t in range(1, 121)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "s"]), "id", "t")
    result = data.duration_hist(panel, "s")
    assert result.bin_width == 3 and result.bin_start[:3].tolist() == [1, 4, 7]
    assert int((result.complete + result.cut).sum()) == 2 and len(result.bin_start) == 37
    assert result.times.tolist() == list(range(1, 111))


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="spells need a discrete state"):
        data.duration_hist(PANEL, "income")
    with pytest.raises(VizError, match="exigent un état discret"):
        data.duration_hist(PANEL, "income", lang="fr")
    with pytest.raises(VizError, match="not a value of 'reform'; its values are 0, 1"):
        data.duration_hist(PANEL, "reform", state=7)
