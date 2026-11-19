"""The computations behind ``participation``, ``states`` and ``transition``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import hand_panel, unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.structure.states import ABSENT, MISSING, check_sort

HAND = hand_panel()
PANEL = unbalanced_panel()


# ---------------------------------------------------------------- participation


def test_participation_is_the_presence_matrix_sorted_by_pattern() -> None:
    result = data.participation(PANEL)
    assert result.present.shape == (PANEL.n_units, 10)
    assert result.present.sum() == PANEL.n_obs
    assert sorted(result.order.tolist()) == list(range(PANEL.n_units))
    # identical patterns are adjacent: the number of changes of pattern equals patterns - 1
    changes = int(np.any(result.present[1:] != result.present[:-1], axis=1).sum())
    assert changes == result.n_patterns - 1
    # the most frequent pattern comes first
    rows, counts = np.unique(result.present, axis=0, return_counts=True)
    first = tuple(result.present[0])
    assert counts[[tuple(r) == first for r in rows].index(True)] == counts.max()


def test_participation_matches_the_observations_of_the_frame() -> None:
    result = data.participation(PANEL)
    seen = set(zip(PANEL.frame["id"], PANEL.frame["t"] - 2000, strict=True))
    for row, label in zip(result.present, result.labels, strict=True):
        assert {int(p) for p in np.flatnonzero(row)} == {t for u, t in seen if u == label}


def test_participation_by_hand() -> None:
    result = data.participation(HAND)
    # A and C are observed in all four periods (C's missing value is a row), B in 2-4, D in 1-2:
    # three patterns, the most frequent first, then by first observed period (D before B)
    assert result.present.shape == (4, 4) and result.n_patterns == 3
    assert result.labels.tolist() == ["A", "C", "D", "B"]
    assert result.positions.tolist() == [0, 1, 2, 3]
    assert result.share_observed == pytest.approx(13 / 16)
    assert result.to_frame().shape == (4, 4) and result.to_frame().index.name == "unit"


def test_participation_order_is_reproducible_and_ties_follow_the_first_period() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2, 3, 3], "t": [1, 2, 2, 3, 1, 2], "x": np.arange(6.0)})
    result = data.participation(xt.xtset(frame, "id", "t"))
    assert result.labels.tolist() == [1, 3, 2]  # 1 and 3 share a pattern, 2 comes later
    assert result.n_patterns == 2


# ---------------------------------------------------------------- states


def test_the_state_map_by_hand() -> None:
    result = data.states(HAND, "d")
    # -2 not observed, -1 value missing, 0 and 1 the states; A and C change, earliest first
    np.testing.assert_array_equal(
        result.grid, [[0, 0, 1, 1], [0, 0, -1, 1], [-2, 0, 0, 0], [0, 0, -2, -2]]
    )
    assert result.order.tolist() == [0, 2, 1, 3] and result.states.tolist() == [0.0, 1.0]
    assert result.n_changing == 2 and result.positions.tolist() == [0, 1, 2, 3]
    assert result.labels.tolist() == ["A", "C", "B", "D"]
    by_unit = data.states(HAND, "d", sort="unit")
    assert by_unit.order.tolist() == [0, 1, 2, 3]
    assert (ABSENT, MISSING) == (-2, -1)


def test_a_variable_with_too_many_values_is_refused_with_the_stata_code() -> None:
    with pytest.raises(VizError) as bad:
        data.states(HAND, "x", max_states=3)
    assert bad.value.stata_code == 134 and "distinct values" in str(bad.value)
    with pytest.raises(VizError, match="valeurs distinctes"):
        data.states(HAND, "x", max_states=3, lang="fr")


def test_sort_and_max_states_are_checked() -> None:
    assert check_sort("unit", 3, None) == "unit"
    with pytest.raises(VizError) as wrong:
        data.states(HAND, "d", sort="random")  # type: ignore[arg-type]
    assert wrong.value.stata_code == 198 and "first_change" in str(wrong.value)
    for bad in (0, -1, 2.5, True):
        with pytest.raises(VizError, match="max_states"):
            check_sort("unit", bad, "en")


def test_states_reads_a_term_and_chooses_a_variable_when_none_is_given() -> None:
    assert data.states(HAND, "L.d").variable == "L.d"
    with pytest.warns(Warning, match="chosen among"):
        assert data.states(HAND).automatic


def test_the_grid_is_tabulated_by_unit_and_position() -> None:
    table = data.states(HAND, "d").to_frame()
    assert table.shape == (4, 4) and table.index.tolist() == ["A", "C", "B", "D"]


# ---------------------------------------------------------------- transition


def test_the_transition_matrix_is_the_xttrans_percentages() -> None:
    result = data.transition(PANEL, "d")
    theirs = PANEL.xttrans("d")
    np.testing.assert_allclose(result.percent, theirs.percent.to_numpy())
    assert result.from_values.tolist() == theirs.percent.index.tolist()
    assert result.to_values.tolist() == theirs.percent.columns.tolist()
    assert (result.n_trans, result.n_bridged) == (theirs.n_trans, theirs.n_bridged)
    np.testing.assert_allclose(result.percent.sum(axis=1), 100.0)  # each row sums to 100


def test_strict_leaves_out_the_pairs_across_a_calendar_gap() -> None:
    bridge, strict = data.transition(PANEL, "d"), data.transition(PANEL, "d", gaps="strict")
    assert strict.gaps == "strict" and strict.n_trans == bridge.n_trans - bridge.n_bridged
    assert bridge.n_bridged > 0


def test_bins_cut_a_continuous_variable_and_the_matrix_is_tabulated() -> None:
    result = data.transition(PANEL, "x", bins=3)
    assert result.percent.shape == (3, 3)
    table = result.to_frame()
    assert table.index.name == "from" and table.columns.name == "to"


def test_a_bad_variable_or_gaps_is_refused() -> None:
    with pytest.raises(VizError, match="needs the name of a discrete variable"):
        data.transition(PANEL, 3)  # type: ignore[arg-type]
    with pytest.raises(VizError, match="nom d'une variable"):
        data.transition(PANEL, "", lang="fr")
    with pytest.raises(Exception, match="gaps"):
        data.transition(PANEL, "d", gaps="loose")  # type: ignore[arg-type]
