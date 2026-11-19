"""The computation behind the figure ``gap_types``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pytest
from tools import galerie

from _panels import gap_panel, hand_panel, synthetic_panel, unbalanced_panel
from pyxtviz import data

PANEL = gap_panel()


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.gap_types(PANEL).n_units == 6
    assert "gap_types" in data.computation_names()


def test_each_unit_has_the_type_written_by_hand() -> None:
    result = data.gap_types(PANEL)
    assert dict(zip(result.labels.tolist(), result.unit_types.tolist(), strict=True)) == {
        "A": "complete",
        "B": "late_entry",
        "C": "early_exit",
        "D": "internal_gap",
        "E": "late_entry+internal_gap",
        "F": "early_exit+internal_gap",
    }


def test_the_counts_follow_the_frequency_then_the_alphabet() -> None:
    result = data.gap_types(PANEL)
    assert result.types == (  # one unit of each: alphabetical order
        "complete",
        "early_exit",
        "early_exit+internal_gap",
        "internal_gap",
        "late_entry",
        "late_entry+internal_gap",
    )
    assert result.units.tolist() == [1] * 6
    assert result.share.tolist() == pytest.approx([1 / 6] * 6)
    assert result.n_complete == 1 and result.n_periods == 6


def test_the_length_of_the_gaps_is_counted_by_hand() -> None:
    result = data.gap_types(PANEL)  # D: one gap of 2 periods; E and F: one gap of 1 each
    assert result.gap_lengths.tolist() == [1, 2] and result.gap_counts.tolist() == [2, 1]
    assert result.n_gaps == 3


def test_a_more_frequent_type_comes_first() -> None:
    result = data.gap_types(hand_panel())  # A, C complete; B late entry; D early exit
    assert result.types == ("complete", "early_exit", "late_entry")
    assert result.units.tolist() == [2, 1, 1] and result.n_gaps == 0
    assert result.gap_lengths.size == 0


@pytest.mark.parametrize("which", ["gap", "unbalanced", "gallery"])
def test_the_numbers_are_those_of_pyxtpanel(which: str) -> None:
    import pyxtpanel as xt

    panel = {
        "gap": PANEL,
        "unbalanced": unbalanced_panel(),
        "gallery": xt.xtset(galerie.gallery_panel(), "country", "year"),
    }[which]
    ours, theirs = data.gap_types(panel), panel.gap_types()
    expected = theirs.counts
    assert list(ours.types) == expected.index.tolist()
    assert ours.units.tolist() == expected["units"].tolist()
    np.testing.assert_allclose(ours.share, expected["share"].to_numpy())
    assert ours.n_periods == theirs.n_periods
    assert ours.unit_types.tolist() == theirs.by_unit["type"].tolist()
    lengths = theirs.length_distribution
    assert ours.gap_lengths.tolist() == lengths.index.tolist()
    assert ours.gap_counts.tolist() == lengths["gaps"].tolist()


def test_a_balanced_panel_has_one_type_and_no_gap() -> None:
    result = data.gap_types(synthetic_panel(12, 5))
    assert result.types == ("complete",) and result.n_gaps == 0 and result.n_complete == 12


def test_the_table_has_the_counts_by_type_and_the_result_is_frozen() -> None:
    result = data.gap_types(PANEL)
    frame = result.to_frame()
    assert list(frame.columns) == ["units", "share"] and frame.index.name == "type"
    assert frame["units"].sum() == 6
    with pytest.raises(AttributeError):
        result.n_periods = 3  # type: ignore[misc]
