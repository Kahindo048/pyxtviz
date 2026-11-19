"""The computation behind the figure ``missing_heatmap``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import hand_panel
from pyxtviz import data
from pyxtviz._errors import VizError, VizWarning

NAN = np.nan


def holes_panel() -> xt.PanelData:
    """Three units over periods 1 to 4, two variables with holes written by hand.

    ``x`` is missing for A in period 2 and for B in periods 2 and 3; ``y`` for A in all periods
    and for C in period 4.  Period 4 has no row for B (B is observed in periods 1 to 3).
    """
    rows = [
        ("A", 1, 1.0, NAN),
        ("A", 2, NAN, NAN),
        ("A", 3, 3.0, NAN),
        ("A", 4, 4.0, NAN),
        ("B", 1, 1.0, 1.0),
        ("B", 2, NAN, 2.0),
        ("B", 3, NAN, 3.0),
        ("C", 1, 1.0, 1.0),
        ("C", 2, 2.0, 2.0),
        ("C", 3, 3.0, 3.0),
        ("C", 4, 4.0, NAN),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.missing_heatmap(holes_panel(), ["x", "y"]).names == ("x", "y")
    assert "missing_heatmap" in data.computation_names()


def test_the_share_by_period_is_counted_by_hand() -> None:
    result = data.missing_heatmap(holes_panel(), ["x", "y"])
    assert result.over == "period" and result.positions is not None
    assert result.positions.tolist() == [0, 1, 2, 3] and result.n_rows.tolist() == [3, 3, 3, 2]
    # x: period 1 none; 2: A and B of 3 rows; 3: B of 3 rows; 4: none of 2 rows
    # y: A in every period, so 1 of 3 rows in periods 1 to 3; period 4: A and C of 2 rows
    np.testing.assert_allclose(
        result.share, [[0, 2 / 3, 1 / 3, 0], [1 / 3, 1 / 3, 1 / 3, 1.0]], atol=1e-12
    )
    np.testing.assert_allclose(result.pct_missing, [100 * 3 / 11, 100 * 5 / 11])
    assert result.any_missing and not result.automatic


def test_the_share_by_unit_is_counted_by_hand_and_the_most_incomplete_come_first() -> None:
    result = data.missing_heatmap(holes_panel(), ["x", "y"], over="unit")
    assert result.over == "unit" and result.positions is None
    # A: x 1/4, y 4/4; B: x 2/3, y 0; C: x 0, y 1/4  -> total share A 1.25, B 0.667, C 0.25
    assert result.labels is not None and result.labels.tolist() == ["A", "B", "C"]
    np.testing.assert_allclose(result.share, [[1 / 4, 2 / 3, 0], [1.0, 0, 1 / 4]])
    assert result.n_rows.tolist() == [4, 3, 4]


@pytest.mark.parametrize("over", ["period", "unit"])
def test_the_shares_are_those_of_pyxtpanel(over: str) -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    names = ["growth", "wage", "trade"]
    ours, theirs = data.missing_heatmap(panel, names, over=over), panel.missing_report(names)  # type: ignore[arg-type]
    if over == "period":
        table = theirs.by_period[names].T.to_numpy()
        np.testing.assert_allclose(ours.share, table)
    else:
        by_unit = theirs.by_unit
        counts = by_unit[names].to_numpy() / by_unit[["T_i"]].to_numpy()
        got = pd.DataFrame(ours.share.T, index=ours.labels, columns=names)
        np.testing.assert_allclose(got.loc[by_unit.index].to_numpy(), counts)
    np.testing.assert_allclose(ours.pct_missing, theirs.by_variable.loc[names, "pct_missing"])


def test_without_variables_every_numeric_one_is_examined_without_a_warning() -> None:
    panel = hand_panel()  # d (a state with one hole in 13 rows) and x
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = data.missing_heatmap(panel)
    assert result.automatic and result.names == ("d", "x")
    assert result.pct_missing.tolist() == pytest.approx([100 / 13, 0.0])


def test_more_than_forty_variables_are_truncated_with_a_warning() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2]})
    for i in range(45):
        frame[f"v{i:02d}"] = [1.0, NAN, 2.0, 3.0]
    panel = xt.xtset(frame, "id", "t")
    with pytest.warns(VizWarning, match="first 40 of the 45"):
        result = data.missing_heatmap(panel)
    assert len(result.names) == 40 and result.names[-1] == "v39"
    assert len(data.missing_heatmap(panel, ["v44", "v00"]).names) == 2  # named: never truncated


def test_the_time_window_keeps_the_periods_asked_for() -> None:
    result = data.missing_heatmap(holes_panel(), ["x"], time=(2, 3))
    assert result.positions is not None and result.positions.tolist() == [1, 2]
    np.testing.assert_allclose(result.share, [[2 / 3, 1 / 3]])
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.missing_heatmap(holes_panel(), ["x"], time=(2010, 2012))


def test_a_period_without_a_row_is_nan_not_zero() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 4, 1, 4], "x": [1.0, NAN, 2.0, 3.0]})
    result = data.missing_heatmap(xt.xtset(frame, "id", "t"), ["x"])  # nobody observed in 2 and 3
    assert result.n_rows.tolist() == [2, 0, 0, 2]
    assert np.isnan(result.share[0, 1:3]).all() and result.share[0, 3] == 0.5


def test_a_bad_option_is_named_in_the_error() -> None:
    with pytest.raises(VizError, match="over must be 'period' or 'unit'"):
        data.missing_heatmap(holes_panel(), ["x"], over="year")  # type: ignore[arg-type]
    with pytest.raises(xt.DataError):
        data.missing_heatmap(holes_panel(), ["nope"])


def test_the_table_and_the_frozen_result() -> None:
    result = data.missing_heatmap(holes_panel(), ["x", "y"], over="unit")
    frame = result.to_frame()
    assert frame.index.tolist() == ["x", "y"] and frame.columns.tolist() == ["A", "B", "C"]
    assert frame.columns.name == "unit"
    assert data.missing_heatmap(holes_panel(), ["x"]).to_frame().columns.name == "position"
    with pytest.raises(AttributeError):
        result.over = "period"  # type: ignore[misc]
