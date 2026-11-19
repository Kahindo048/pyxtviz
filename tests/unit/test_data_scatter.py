"""The computation behind the figure ``scatter``, compared with pandas and ``numpy.polyfit``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.scatter import ScatterData, check_part, split_pair

PANEL = unbalanced_panel()


def test_the_between_points_are_the_unit_means_of_the_rows_where_both_are_seen() -> None:
    result = data.scatter(PANEL, "z", "x")
    means = PANEL.frame.groupby("id")[["z", "x"]].mean()
    np.testing.assert_allclose(result.between.x, means["z"].to_numpy())
    np.testing.assert_allclose(result.between.y, means["x"].to_numpy())
    np.testing.assert_allclose(result.between.slope, np.polyfit(means["z"], means["x"], 1)[0])
    np.testing.assert_allclose(result.between.intercept, np.polyfit(means["z"], means["x"], 1)[1])


def test_the_within_points_are_the_deviations_from_the_unit_means() -> None:
    result = data.scatter(PANEL, "z", "x")
    frame = PANEL.frame.sort_values(["id", "t"])
    dev = frame[["z", "x"]] - frame.groupby("id")[["z", "x"]].transform("mean")
    np.testing.assert_allclose(result.within.x, dev["z"].to_numpy())
    np.testing.assert_allclose(result.within.y, dev["x"].to_numpy())
    assert result.within.x.size == PANEL.n_obs
    np.testing.assert_allclose(result.within.x.mean(), 0.0, atol=1e-12)


def test_only_the_rows_where_both_variables_are_seen_count_and_the_means_follow() -> None:
    x = np.array([1.0, 2.0, np.nan, 4.0])
    y = np.array([1.0, np.nan, 3.0, 5.0])
    unit = np.array([0, 0, 1, 1])
    between = split_pair(x, y, unit, 2, "between")
    assert between.x.tolist() == [1.0, 4.0] and between.y.tolist() == [1.0, 5.0]
    assert split_pair(x, y, unit, 2, "within").x.size == 2


def test_a_degenerate_panel_has_no_line() -> None:
    constant = split_pair(np.ones(4), np.arange(4.0), np.array([0, 0, 1, 1]), 2, "between")
    assert np.isnan(constant.slope) and np.isnan(constant.intercept)
    single = split_pair(np.array([1.0]), np.array([2.0]), np.array([0]), 1, "between")
    assert np.isnan(single.slope) and single.x.size == 1


def test_terms_are_read_in_their_canonical_name() -> None:
    result = data.scatter(PANEL, "L1.z", "D.x")
    assert (result.x_name, result.y_name) == ("L.z", "D.x")


def test_the_result_tabulates_the_points_of_both_panels() -> None:
    result = data.scatter(PANEL, "z", "x")
    assert isinstance(result, ScatterData)
    table = result.to_frame()
    assert list(table.columns) == ["part", "x", "y"]
    assert (table["part"] == "between").sum() == PANEL.n_units
    assert (table["part"] == "within").sum() == PANEL.n_obs


def test_a_missing_variable_is_the_error_of_pyxtpanel_with_close_names() -> None:
    with pytest.raises(Exception, match="z"):
        data.scatter(PANEL, "zz", "x")
    frame = PANEL.frame.assign(text="a")
    with pytest.raises(Exception, match="numeric"):
        data.scatter(xt.xtset(frame, "id", "t"), "text", "x")


def test_part_is_checked_and_asks_for_one_or_two_panels() -> None:
    assert check_part("both", None) == ("between", "within")
    assert check_part("within", None) == ("within",)
    with pytest.raises(VizError, match="part must be"):
        check_part("total", "en")
    with pytest.raises(VizError, match="part doit valoir"):
        check_part("total", "fr")


def test_the_same_panel_with_no_overlap_gives_empty_samples() -> None:
    frame = pd.DataFrame({"id": [1, 1], "t": [1, 2], "x": [1.0, np.nan], "y": [np.nan, 2.0]})
    result = data.scatter(xt.xtset(frame, "id", "t"), "x", "y")
    assert result.between.x.size == 0 and result.within.x.size == 0
    assert np.isnan(result.between.slope)
