"""The computation behind ``unit_radar``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.unit_radar import DEFAULT_SAMPLE, MAX_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
VARIABLES = ["growth", "income", "wage", "trade"]


def hand_panel() -> xt.PanelData:
    """Three units, two periods; means a: 1, 2, 5; b: 10, 30, 20; c: 100, 100, 200."""
    rows = []
    for unit, (a, b, c) in zip(
        "XYZ", ((1.0, 10.0, 100.0), (2.0, 30.0, 100.0), (5.0, 20.0, 200.0)), strict=True
    ):
        rows += [(unit, 1, a - 1, b - 5, c), (unit, 2, a + 1, b + 5, c)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "a", "b", "c"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.unit_radar(PANEL, VARIABLES).names == tuple(VARIABLES)
    assert "unit_radar" in data.computation_names()


def test_the_means_are_scaled_from_the_lowest_to_the_highest_unit_written_by_hand() -> None:
    result = data.unit_radar(hand_panel(), ["a", "b", "c"], sample=3)
    assert result.labels.tolist() == ["X", "Y", "Z"]
    assert result.mean.tolist() == [[1.0, 10.0, 100.0], [2.0, 30.0, 100.0], [5.0, 20.0, 200.0]]
    assert result.low.tolist() == [1.0, 10.0, 100.0] and result.high.tolist() == [5.0, 30.0, 200.0]
    np.testing.assert_allclose(result.scaled, [[0.0, 0.0, 0.0], [0.25, 1.0, 0.0], [1.0, 0.5, 1.0]])


def test_the_scaling_uses_every_unit_whatever_the_units_drawn() -> None:
    two = data.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    every = data.unit_radar(PANEL, VARIABLES, sample=6)
    np.testing.assert_allclose(two.low, every.low)
    np.testing.assert_allclose(two.high, every.high)
    means = PANEL.frame.groupby("country")[VARIABLES].mean()
    expected = ((means - means.min()) / (means.max() - means.min())).loc[["C03", "C17"]]
    np.testing.assert_allclose(two.scaled, expected.to_numpy())
    assert two.scaled.min() >= 0 and two.scaled.max() <= 1


def test_a_sample_is_drawn_by_default_and_named_units_are_used() -> None:
    assert data.unit_radar(PANEL, VARIABLES).labels.size == DEFAULT_SAMPLE == 4
    assert data.unit_radar(PANEL, VARIABLES, units=["C03", "C17"]).labels.tolist() == ["C03", "C17"]
    assert MAX_UNITS == 6


def test_a_unit_without_a_value_has_no_point_on_that_spoke() -> None:
    rows = [
        ("A", 1, 1.0, np.nan, 1.0),
        ("A", 2, 2.0, np.nan, 2.0),
        ("B", 1, 3.0, 5.0, 4.0),
        ("C", 1, 5.0, 9.0, 7.0),
    ]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "a", "b", "c"]), "id", "t")
    result = data.unit_radar(panel, ["a", "b", "c"], sample=3)
    assert np.isnan(result.scaled[0, 1]) and np.isfinite(result.scaled[1:, 1]).all()


def test_the_frame_has_a_row_per_unit() -> None:
    frame = data.unit_radar(hand_panel(), ["a", "b", "c"], sample=3).to_frame()
    assert frame.index.tolist() == ["X", "Y", "Z"] and frame.columns.tolist() == ["a", "b", "c"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give between 3 and 12 variables"):
        data.unit_radar(PANEL, ["growth", "income"])
    with pytest.raises(VizError, match="donnez entre 3 et 12 variables"):
        data.unit_radar(PANEL, ["growth", "income"], lang="fr")
    with pytest.raises(VizError, match="draws at most 6 units, 8 were asked for"):
        data.unit_radar(PANEL, VARIABLES, sample=8)
    flat = xt.xtset(
        pd.DataFrame({"id": [1, 2, 3], "t": 1, "a": [1.0, 2, 3], "b": [4.0, 5, 6], "c": 7.0}),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="the variable 'c' has the same mean in every unit"):
        data.unit_radar(flat, ["a", "b", "c"])
