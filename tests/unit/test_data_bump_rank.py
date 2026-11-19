"""The computation behind ``bump_rank``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.bump_rank import DEFAULT_UNITS, rank_rows

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Four units, three periods; B and C tie in period 2, D is missing in period 1."""
    rows = [
        ("A", 1, 10.0), ("A", 2, 30.0), ("A", 3, 20.0),
        ("B", 1, 20.0), ("B", 2, 20.0), ("B", 3, 30.0),
        ("C", 1, 30.0), ("C", 2, 20.0), ("C", 3, 10.0),
        ("D", 2, 10.0), ("D", 3, 40.0),
    ]  # fmt: skip
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.bump_rank(PANEL, "output").variable == "output"
    assert "bump_rank" in data.computation_names()


def test_ties_share_the_best_rank_and_the_ranks_of_each_period_are_written_by_hand() -> None:
    values = np.array([10.0, 20.0, 30.0, 30.0, 20.0, np.nan, 5.0])
    period = np.array([0, 0, 0, 1, 1, 1, 1])
    ranks = rank_rows(values, period, np.ones(7, dtype=bool))
    assert ranks[:3].tolist() == [3, 2, 1]  # highest first
    assert ranks[3:5].tolist() == [1, 2] and np.isnan(ranks[5]) and ranks[6] == 3
    tied = rank_rows(np.array([5.0, 5.0, 1.0]), np.zeros(3, dtype=int), np.ones(3, dtype=bool))
    assert tied.tolist() == [1, 1, 3]  # two units tied for the first place, the next is third
    low = rank_rows(values, period, np.ones(7, dtype=bool), ascending=True)
    assert low[:3].tolist() == [1, 2, 3]


def test_the_ranks_of_each_unit_are_those_of_the_table_by_hand() -> None:
    result = data.bump_rank(hand_panel(), "x", n=4)
    ranks = dict(zip(result.labels, result.rank, strict=True))
    np.testing.assert_array_equal(ranks["A"], [3, 1, 3])
    np.testing.assert_array_equal(ranks["B"], [2, 2, 2])  # tied with C in period 2: both 2nd
    np.testing.assert_array_equal(ranks["C"], [1, 2, 4])
    assert np.isnan(ranks["D"][0]) and ranks["D"][1:].tolist() == [4, 1]
    assert result.n_ranked.tolist() == [3, 4, 4]


def test_the_units_followed_are_the_ones_with_the_best_average_rank() -> None:
    result = data.bump_rank(PANEL, "output")
    assert result.labels.size == DEFAULT_UNITS == 8 and np.all(np.diff(result.mean_rank) >= 0)
    frame = PANEL.frame.copy()
    frame["rank"] = frame.groupby("year")["output"].rank(ascending=False, method="min")
    mean = frame.groupby("country")["rank"].agg(["mean", "count"])
    best = mean[mean["count"] >= 6].sort_values("mean").head(8)
    assert result.labels.tolist() == best.index.tolist()
    np.testing.assert_allclose(result.mean_rank, best["mean"].to_numpy())


def test_ascending_ranks_the_lowest_value_first() -> None:
    top = data.bump_rank(PANEL, "output", n=3)
    bottom = data.bump_rank(PANEL, "output", n=3, ascending=True)
    assert bottom.ascending and set(top.labels).isdisjoint(bottom.labels)


def test_named_units_and_bold_units_are_followed() -> None:
    named = data.bump_rank(PANEL, "output", follow=["C03", "C05"])
    assert sorted(named.labels.tolist()) == ["C03", "C05"]
    bold = data.bump_rank(PANEL, "output", bold=["C03"])
    assert "C03" in bold.labels.tolist() and bold.labels[bold.highlight].tolist() == ["C03"]


def test_a_time_window_ranks_within_its_periods() -> None:
    result = data.bump_rank(PANEL, "output", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5] and result.rank.shape[1] == 3
    assert result.to_frame().shape == (8, 3)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of units from 2 to 30"):
        data.bump_rank(PANEL, "output", n=1)
    with pytest.raises(VizError, match="donnez un nombre entier d'unités de 2 à 30"):
        data.bump_rank(PANEL, "output", n=99, lang="fr")
    one = xt.xtset(pd.DataFrame({"id": [1, 1], "t": [1, 2], "x": [1.0, 2.0]}), "id", "t")
    with pytest.raises(VizError, match="fewer than 2 units are ranked"):
        data.bump_rank(one, "x")
