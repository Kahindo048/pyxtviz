"""The computation behind ``variation_scatter``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizWarning

NAMES = ["v", "ti", "cm", "c"]


def kinds_panel() -> xt.PanelData:
    """Two units over three periods, one variable of each kind.

    ``v`` varies; ``ti`` changes between units only; ``cm`` is the same for both units in each
    period (it only changes over time); ``c`` is constant.
    """
    frame = pd.DataFrame(
        {
            "id": ["A"] * 3 + ["B"] * 3,
            "t": [1, 2, 3] * 2,
            "v": [1.0, 2.0, 3.0, 2.0, 2.0, 4.0],
            "ti": [5.0, 5.0, 5.0, 7.0, 7.0, 7.0],
            "cm": [1.0, 2.0, 3.0, 1.0, 2.0, 3.0],
            "c": [9.0] * 6,
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.variation_scatter(kinds_panel(), ["v"]).names == ("v",)
    assert "variation_scatter" in data.computation_names()


def test_the_kinds_are_those_written_by_hand() -> None:
    result = data.variation_scatter(kinds_panel(), NAMES)
    assert result.kinds == ("varying", "time_invariant", "common", "constant")


def test_the_within_share_and_the_changing_units_are_computed_by_hand() -> None:
    result = data.variation_scatter(kinds_panel(), NAMES)
    # v: unit means 2 and 8/3, within sum of squares 2 + 24/9, total sum of squares 16/3, N - 1 = 5
    assert result.within_share[0] == pytest.approx((14 / 3 / 5) / (16 / 3 / 5))  # 0.875
    assert result.within_share[1] == 0.0  # ti never changes within a unit
    assert result.within_share[2] == pytest.approx(1.0)  # both unit means equal the overall mean
    assert np.isnan(result.within_share[3])  # a constant has no variance to share
    assert result.units_varying_share.tolist()[:3] == [1.0, 0.0, 1.0]
    assert result.units.tolist() == [2, 2, 2, 2] and result.units_varying.tolist() == [2, 0, 2, 0]


@pytest.mark.parametrize("which", ["unbalanced", "gallery"])
def test_the_numbers_are_those_of_variation_and_residual_variation_of_pyxtpanel(
    which: str,
) -> None:
    panel, names = {
        "unbalanced": (unbalanced_panel(), ["x", "z", "d"]),
        "gallery": (
            xt.xtset(galerie.gallery_panel(), "country", "year"),
            ["growth", "income", "regime", "reform", "wage", "trade"],
        ),
    }[which]
    ours = data.variation_scatter(panel, names)
    table = panel.variation(names).table.loc[names]
    assert list(ours.kinds) == table["kind"].tolist()
    assert ours.units.tolist() == table["units"].tolist()
    assert ours.units_varying.tolist() == table["units_varying"].tolist()
    np.testing.assert_allclose(ours.units_varying_share, table["share_units_varying"])
    resid = panel.residual_variation(names, ["within"]).table
    shares = resid.xs("within", level="transform").loc[names, "variance_share"]
    np.testing.assert_allclose(ours.within_share, shares)


def test_without_variables_the_numeric_ones_are_taken_without_a_warning() -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    result = data.variation_scatter(panel)
    assert result.automatic and result.names == (
        "growth",
        "income",
        "regime",
        "reform",
        "wage",
        "trade",
        "output",
    )


def test_more_than_forty_variables_are_truncated_with_a_warning() -> None:
    frame = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2]})
    for i in range(45):
        frame[f"v{i:02d}"] = [1.0, 2.0, 3.0, 5.0]
    with pytest.warns(VizWarning, match="first 40 of the 45"):
        assert len(data.variation_scatter(xt.xtset(frame, "id", "t")).names) == 40


def test_a_variable_with_one_value_has_no_within_share() -> None:
    frame = pd.DataFrame(
        {"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "x": [np.nan, np.nan, 3.0, np.nan]}
    )
    result = data.variation_scatter(xt.xtset(frame, "id", "t"), ["x"])
    assert np.isnan(result.within_share[0]) and result.kinds == ("constant",)
    assert result.units.tolist() == [1] and result.units_varying.tolist() == [0]


def test_the_table_and_the_frozen_result() -> None:
    result = data.variation_scatter(kinds_panel(), NAMES)
    frame = result.to_frame()
    assert frame.index.tolist() == NAMES and frame["kind"].tolist() == list(result.kinds)
    assert list(frame.columns) == [
        "within_share",
        "units",
        "units_varying",
        "share_units_varying",
        "kind",
    ]
    with pytest.raises(AttributeError):
        result.automatic = True  # type: ignore[misc]
