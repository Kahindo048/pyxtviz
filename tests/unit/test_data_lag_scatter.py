"""The computation behind ``lag_scatter``: by hand, and against ``autocorr`` of pyxtpanel."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import synthetic_panel, unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.lag_scatter import MAX_LAG


def gap_panel() -> xt.PanelData:
    """A: x = 1, 2, 4, 8 in periods 1 to 4; B: x = 3, 5, 9 in periods 1, 2 and 4 (no period 3)."""
    rows = [("A", t, x) for t, x in zip(range(1, 5), (1.0, 2.0, 4.0, 8.0), strict=True)] + [
        ("B", 1, 3.0),
        ("B", 2, 5.0),
        ("B", 4, 9.0),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.lag_scatter(gap_panel(), "x").variable == "x"
    assert "lag_scatter" in data.computation_names()


def test_the_pairs_are_those_written_by_hand_and_a_gap_removes_a_pair() -> None:
    result = data.lag_scatter(gap_panel(), "x")
    # A: (1, 2), (2, 4), (4, 8); B: (3, 5) only, because period 3 is missing for B
    assert result.overall.x.tolist() == [1.0, 2.0, 4.0, 3.0]
    assert result.overall.y.tolist() == [2.0, 4.0, 8.0, 5.0]
    assert result.lag == 1 and result.n_pairs == 4
    mean_a, mean_b = 15 / 4, 17 / 3  # the mean of all the observed values of each unit
    shift = np.array([mean_a, mean_a, mean_a, mean_b])
    np.testing.assert_allclose(result.within.x, np.array([1.0, 2.0, 4.0, 3.0]) - shift)
    np.testing.assert_allclose(result.within.y, np.array([2.0, 4.0, 8.0, 5.0]) - shift)


def test_the_lines_and_correlations_are_those_of_numpy() -> None:
    result = data.lag_scatter(gap_panel(), "x")
    slope, intercept = np.polyfit(result.overall.x, result.overall.y, 1)
    assert (result.overall.slope, result.overall.intercept) == pytest.approx((slope, intercept))
    assert result.rho_overall == pytest.approx(
        np.corrcoef(result.overall.x, result.overall.y)[0, 1]
    )
    assert result.within.slope == pytest.approx(np.polyfit(result.within.x, result.within.y, 1)[0])
    assert result.rho_within == pytest.approx(np.corrcoef(result.within.x, result.within.y)[0, 1])


def test_a_longer_lag_pairs_periods_that_far_apart() -> None:
    result = data.lag_scatter(gap_panel(), "x", lag=2)
    # A: (1, 4), (2, 8); B: (3 in period 2 -> 9 in period 4)... period 2 to 4 is two apart: (5, 9)
    assert sorted(zip(result.overall.x.tolist(), result.overall.y.tolist(), strict=True)) == [
        (1.0, 4.0),
        (2.0, 8.0),
        (5.0, 9.0),
    ]


@pytest.mark.parametrize("which", ["unbalanced", "gallery"])
@pytest.mark.parametrize("lag", [1, 2])
def test_the_within_correlation_is_the_autocorrelation_of_pyxtpanel(which: str, lag: int) -> None:
    panel, name = {
        "unbalanced": (unbalanced_panel(), "x"),
        "gallery": (xt.xtset(galerie.gallery_panel(), "country", "year"), "growth"),
    }[which]
    ours = data.lag_scatter(panel, name, lag=lag)
    theirs = panel.autocorr(name, lag).table.loc[lag]
    assert ours.rho_within == pytest.approx(theirs["rho"]) and ours.n_pairs == theirs["n"]


def test_the_lag_must_be_a_whole_number_in_range() -> None:
    for bad in (0, -1, MAX_LAG + 1, 1.5, "1", True):
        with pytest.raises(VizError, match="lag must be a whole number from 1 to 50"):
            data.lag_scatter(gap_panel(), "x", lag=bad)  # type: ignore[arg-type]
    assert data.lag_scatter(synthetic_panel(5, 60), "growth", lag=50).lag == 50


def test_no_pair_at_that_distance_is_an_error_that_says_so() -> None:
    with pytest.raises(VizError, match="two periods 5 apart"):
        data.lag_scatter(gap_panel(), "x", lag=5)


def test_a_term_is_read_like_a_column_and_the_variable_can_be_chosen() -> None:
    assert data.lag_scatter(gap_panel(), "D.x").variable == "D.x"
    with pytest.warns(Warning, match="chosen among"):
        result = data.lag_scatter(synthetic_panel(6, 5))
    assert result.automatic and result.variable == "growth"


def test_the_table_and_the_frozen_result() -> None:
    result = data.lag_scatter(gap_panel(), "x")
    frame = result.to_frame()
    assert list(frame.columns) == ["part", "earlier", "now"] and len(frame) == 8
    assert frame["part"].tolist() == ["overall"] * 4 + ["within"] * 4
    with pytest.raises(AttributeError):
        result.lag = 3  # type: ignore[misc]
