"""The computation behind ``cd_heatmap``: by hand, against pandas and against ``pyxtpanel``."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """A rises, B doubles A, C falls; D is seen in two periods only; E is constant."""
    series = {
        "A": [1.0, 2.0, 3.0, 4.0],
        "B": [2.0, 4.0, 6.0, 8.0],
        "C": [4.0, 3.0, 2.0, 1.0],
        "D": [1.0, 5.0, NAN, NAN],
        "E": [5.0, 5.0, 5.0, 5.0],
    }
    rows = [(unit, t + 1, v) for unit, values in series.items() for t, v in enumerate(values)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.cd_heatmap(hand_panel(), "x").variable == "x"
    assert "cd_heatmap" in data.computation_names()


def test_the_correlations_are_written_by_hand() -> None:
    result = data.cd_heatmap(hand_panel(), "x")
    assert result.labels.tolist() == ["A", "B", "C", "D", "E"]
    corr = result.corr
    # A and B move together, C moves against both; D shares two periods, E never varies
    assert corr[0, 1] == pytest.approx(1.0) and corr[0, 2] == pytest.approx(-1.0)
    assert corr[1, 2] == pytest.approx(-1.0)
    assert np.isnan(corr[3, :3]).all() and np.isnan(corr[:3, 3]).all()  # D: 2 periods in common
    assert np.isnan(corr[4]).all() and np.isnan(corr[:, 4]).all()  # E is constant, diagonal too
    np.testing.assert_allclose(np.diag(corr)[:3], 1.0)
    np.testing.assert_array_equal(corr, corr.T)  # symmetric to the last bit


def test_the_overlaps_count_the_periods_both_units_are_observed() -> None:
    overlap = data.cd_heatmap(hand_panel(), "x").dependence.overlap
    assert overlap[0, 1] == 4 and overlap[0, 3] == 2 and overlap[3, 3] == 2
    assert overlap[0, 4] == 0  # E is constant: no period counts for it


def test_the_cd_statistic_is_the_sum_of_the_weighted_correlations_over_the_pairs_used() -> None:
    result = data.cd_heatmap(hand_panel(), "x")
    dependence = result.dependence
    assert dependence.n_pairs == 3 and result.n_possible_pairs == 10
    assert dependence.average == pytest.approx(-1 / 3)
    assert dependence.average_abs == pytest.approx(1.0)
    # the pairs (A,B) +1, (A,C) -1, (B,C) -1 over 4 periods each: 2 * (-1) / sqrt(3)
    assert dependence.cd == pytest.approx(-2 / math.sqrt(3))
    assert dependence.pvalue == pytest.approx(math.erfc(abs(dependence.cd) / math.sqrt(2)))


@pytest.mark.parametrize("variable", ["income", "growth", "wage", "trade"])
def test_the_statistic_is_the_one_of_the_pesaran_cd_test_of_pyxtpanel(variable: str) -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    result = data.cd_heatmap(panel, variable).dependence
    theirs = panel.cross_section_dependence(variable, test="pesaran_cd")
    assert result.cd == pytest.approx(theirs.statistic, abs=1e-9)
    assert result.pvalue == pytest.approx(theirs.pvalue, abs=1e-9)
    quantities = theirs.details["value"]
    assert result.average == pytest.approx(quantities["average_correlation"])
    assert result.average_abs == pytest.approx(quantities["average_abs_correlation"])
    assert result.n_pairs == quantities["pairs"]


def test_the_matrix_is_the_pairwise_correlation_of_pandas_on_an_unbalanced_panel() -> None:
    panel = synthetic_panel(18, 12, drop=0.12, seed=4)
    result = data.cd_heatmap(panel, "growth", sample=18)
    pivot = panel.frame.pivot(index="year", columns="country", values="growth")
    expected = pivot.corr(min_periods=3)  # each pair over the periods both have
    assert result.labels.tolist() == expected.columns.tolist()
    np.testing.assert_allclose(result.corr, expected.to_numpy(), atol=1e-10, equal_nan=True)
    theirs = panel.cross_section_dependence("growth", test="pesaran_cd")
    assert result.dependence.cd == pytest.approx(theirs.statistic, abs=1e-9)


def test_a_time_window_and_a_minimum_overlap_change_what_a_pair_is_made_of() -> None:
    panel = synthetic_panel(18, 12, drop=0.12, seed=4)
    pivot = panel.frame.pivot(index="year", columns="country", values="growth")
    window = data.cd_heatmap(panel, "growth", sample=18, time=(2002, 2007))
    inside = pivot.loc[2002:2007].corr(min_periods=3)
    np.testing.assert_allclose(window.corr, inside.to_numpy(), atol=1e-10, equal_nan=True)
    strict = data.cd_heatmap(panel, "growth", sample=18, min_overlap=11)
    assert (
        strict.dependence.n_pairs < data.cd_heatmap(panel, "growth", sample=18).dependence.n_pairs
    )
    off = ~np.eye(18, dtype=bool)  # pandas blanks the diagonal of a unit seen fewer times too
    np.testing.assert_allclose(
        strict.corr[off], pivot.corr(min_periods=11).to_numpy()[off], atol=1e-10, equal_nan=True
    )
    np.testing.assert_array_equal(np.diag(strict.corr), 1.0)  # a unit is its own correlation


def test_ordered_by_correlation_the_matrix_is_the_same_one_permuted() -> None:
    panel = synthetic_panel(18, 12, drop=0.12, seed=4)
    plain = data.cd_heatmap(panel, "growth", sample=18).to_frame()
    ordered = data.cd_heatmap(panel, "growth", sample=18, sort="correlation")
    pd.testing.assert_frame_equal(ordered.to_frame(), plain.loc[ordered.labels, ordered.labels])
    off = ordered.corr.copy()
    np.fill_diagonal(off, np.nan)
    means = np.nanmean(off, axis=1)
    assert np.all(np.diff(means) <= 1e-12)  # the most correlated with the others first
    assert ordered.dependence.cd == data.cd_heatmap(panel, "growth", sample=18).dependence.cd


def test_a_sample_of_the_units_is_drawn_and_the_matrix_is_that_of_those_units() -> None:
    panel = synthetic_panel(40, 10, seed=2)
    result = data.cd_heatmap(panel, "growth", sample=12, seed=5)
    assert result.n_units == 12 and result.selection.strategy == "random"
    pivot = panel.frame.pivot(index="year", columns="country", values="growth")
    kept = pivot[result.labels.tolist()]
    np.testing.assert_allclose(result.corr, kept.corr(min_periods=3).to_numpy(), atol=1e-10)
    default = data.cd_heatmap(panel, "growth")
    assert default.n_units == 40  # the default sample is 60: every unit here
    assert data.cd_heatmap(synthetic_panel(100, 6), "growth").n_units == 60


def test_highlighted_units_are_given_by_their_row_on_the_map() -> None:
    panel = synthetic_panel(10, 8, seed=2)
    result = data.cd_heatmap(panel, "growth", highlight=["C03", "C07"], sort="correlation")
    assert [result.labels[row] for row in result.highlight.tolist()] == ["C03", "C07"]


def test_the_frame_is_the_matrix_with_the_units_for_index_and_columns() -> None:
    frame = data.cd_heatmap(hand_panel(), "x").to_frame()
    assert frame.index.tolist() == frame.columns.tolist() == ["A", "B", "C", "D", "E"]
    assert frame.loc["A", "B"] == pytest.approx(1.0)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    panel = hand_panel()
    with pytest.raises(VizError, match="sort must be 'unit' or 'correlation'"):
        data.cd_heatmap(panel, "x", sort="name")  # type: ignore[arg-type]
    for bad in (1, 2.5, True, "3"):
        with pytest.raises(VizError, match="min_overlap must be a whole number of at least 2"):
            data.cd_heatmap(panel, "x", min_overlap=bad)  # type: ignore[arg-type]
    with pytest.raises(VizError, match="min_overlap doit être un entier"):
        data.cd_heatmap(panel, "x", min_overlap=1, lang="fr")
    two = xt.xtset(
        pd.DataFrame({"id": list("AABB"), "t": [1, 2, 1, 2], "x": [1.0, 2.0, 2.0, 1.0]}), "id", "t"
    )
    with pytest.raises(VizError, match="at least 3 units with values, got 2"):
        data.cd_heatmap(two, "x")
    monkeypatch.setattr("pyxtviz.data.diagnostics.cd_heatmap.MAX_UNITS", 3)
    with pytest.raises(VizError, match="would make a matrix of 25 cells"):
        data.cd_heatmap(panel, "x", sample=5)
