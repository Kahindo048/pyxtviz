"""The computation behind ``corr_heatmap``: against ``xtcorr`` of pyxtpanel and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError


def two_units() -> xt.PanelData:
    """A: x = y = 1, 2, 3; B: x = 4, 5, 6 and y = 6, 5, 4 (overall 0.7714, between 1, within 0)."""
    frame = pd.DataFrame(
        {
            "id": ["A"] * 3 + ["B"] * 3,
            "t": [1, 2, 3] * 2,
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "y": [1.0, 2.0, 3.0, 6.0, 5.0, 4.0],
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.corr_heatmap(two_units(), ["x", "y"]).names == ("x", "y")
    assert "corr_heatmap" in data.computation_names()


def test_the_three_matrices_are_computed_by_hand() -> None:
    result = data.corr_heatmap(two_units(), ["x", "y"])
    assert result.corr["overall"][0, 1] == pytest.approx(13.5 / 17.5)
    assert result.corr["between"][0, 1] == pytest.approx(1.0)
    assert result.corr["within"][0, 1] == pytest.approx(0.0, abs=1e-12)
    assert result.n["between"][0, 0] == 2 and result.n["overall"][0, 0] == 6


@pytest.mark.parametrize("which", ["unbalanced", "gallery"])
def test_the_matrices_are_those_of_xtcorr_of_pyxtpanel(which: str) -> None:
    panel, names = {
        "unbalanced": (unbalanced_panel(), ["x", "z"]),
        "gallery": (
            xt.xtset(galerie.gallery_panel(), "country", "year"),
            ["growth", "income", "wage", "trade"],
        ),
    }[which]
    ours, theirs = data.corr_heatmap(panel, names), panel.xtcorr(names)
    for kind in ("overall", "between", "within"):
        np.testing.assert_allclose(ours.corr[kind], theirs.corr[kind].to_numpy(), equal_nan=True)
        np.testing.assert_allclose(ours.n[kind], theirs.n[kind].to_numpy())


def test_without_variables_the_first_ones_that_change_are_chosen() -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    result = data.corr_heatmap(panel)
    assert result.automatic and result.names[:2] == ("growth", "income") and len(result.names) == 6


def test_a_single_variable_is_refused_with_the_option_named() -> None:
    with pytest.raises(VizError, match="at least two variables, got 1"):
        data.corr_heatmap(two_units(), ["x"])
    with pytest.raises(VizError, match="at least two variables, got 1"):
        data.corr_heatmap(two_units(), "x")


def test_the_table_and_the_frozen_result() -> None:
    result = data.corr_heatmap(two_units(), ["x", "y"])
    frame = result.to_frame()
    assert frame.index.names == ["kind", "variable"] and len(frame) == 6
    assert frame.loc[("between", "x"), "y"] == pytest.approx(1.0)
    with pytest.raises(AttributeError):
        result.automatic = True  # type: ignore[misc]
