"""The computation behind ``variance_decomposition``: by hand, and against ``pyxtpanel.xtsum``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizWarning


def small_panel() -> xt.PanelData:
    """A: x = 1, 3; B: x = 5, 9.  ``z`` never changes within a unit and ``c`` is constant."""
    frame = pd.DataFrame(
        {
            "id": ["A", "A", "B", "B"],
            "t": [1, 2, 1, 2],
            "x": [1.0, 3.0, 5.0, 9.0],
            "z": [4.0, 4.0, 8.0, 8.0],
            "c": [1.0, 1.0, 1.0, 1.0],
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.variance_decomposition(small_panel(), ["x"]).names == ("x",)
    assert "variance_decomposition" in data.computation_names()


def test_the_standard_deviations_and_shares_are_computed_by_hand() -> None:
    result = data.variance_decomposition(small_panel(), ["x"])
    assert result.sd_overall[0] == pytest.approx(np.sqrt(35 / 3))  # 1, 3, 5, 9 around 4.5: SS 35
    assert result.sd_between[0] == pytest.approx(np.sqrt(12.5))  # unit means 2 and 7
    assert result.sd_within[0] == pytest.approx(np.sqrt(10 / 3))  # deviations -1, 1, -2, 2; N - 1
    expected = (10 / 3) / (12.5 + 10 / 3)
    assert result.within_share[0] == pytest.approx(expected)
    assert result.between_share[0] == pytest.approx(1 - expected)
    assert (result.n_obs[0], result.n_units[0]) == (4, 2)


def test_a_variable_that_never_changes_within_a_unit_is_all_between() -> None:
    result = data.variance_decomposition(small_panel(), ["z"])
    assert result.sd_within[0] == 0.0
    assert result.within_share[0] == 0.0 and result.between_share[0] == 1.0


def test_a_constant_variable_has_no_shares() -> None:
    result = data.variance_decomposition(small_panel(), ["c"])
    assert result.sd_between[0] == 0.0 and result.sd_within[0] == 0.0
    assert np.isnan(result.within_share[0]) and np.isnan(result.between_share[0])


@pytest.mark.parametrize("which", ["unbalanced", "gallery"])
def test_the_numbers_are_those_of_xtsum_of_pyxtpanel(which: str) -> None:
    panel, names = {
        "unbalanced": (unbalanced_panel(), ["x", "z", "d"]),
        "gallery": (
            xt.xtset(galerie.gallery_panel(), "country", "year"),
            ["growth", "income", "wage", "trade"],
        ),
    }[which]
    ours = data.variance_decomposition(panel, names)
    theirs = panel.xtsum(names).scalars.loc[names]
    np.testing.assert_allclose(ours.sd_overall, theirs["sd"])
    np.testing.assert_allclose(ours.sd_between, theirs["sd_b"])
    np.testing.assert_allclose(ours.sd_within, theirs["sd_w"])
    np.testing.assert_allclose(ours.within_share, theirs["within_share"])
    np.testing.assert_array_equal(ours.n_obs, theirs["N"].to_numpy().astype(int))
    np.testing.assert_array_equal(ours.n_units, theirs["n"].to_numpy().astype(int))


def test_a_term_is_read_like_a_column() -> None:
    result = data.variance_decomposition(small_panel(), ["D.x"])  # the first difference: 2 and 4
    assert result.names == ("D.x",) and result.n_obs[0] == 2


def test_without_variables_the_first_ones_that_change_are_chosen_with_a_warning() -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")  # 6 variables: growth first
    result = data.variance_decomposition(panel)
    assert result.automatic and result.names[0] == "growth" and len(result.names) == 6
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2]})
    for i in range(8):
        frame[f"v{i}"] = [1.0, 2.0, 3.0, 5.0 + i]
    with pytest.warns(VizWarning, match="chosen among"):
        assert len(data.variance_decomposition(xt.xtset(frame, "id", "t")).names) == 6


def test_the_table_and_the_frozen_result() -> None:
    result = data.variance_decomposition(small_panel(), ["x", "z"])
    frame = result.to_frame()
    assert frame.index.tolist() == ["x", "z"] and frame.index.name == "variable"
    assert list(frame.columns) == [
        "n_obs",
        "n_units",
        "sd_overall",
        "sd_between",
        "sd_within",
        "between_share",
        "within_share",
    ]
    with pytest.raises(AttributeError):
        result.automatic = True  # type: ignore[misc]
