"""The computation behind ``parallel_coordinates``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.parallel_coordinates import DEFAULT_SAMPLE

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
VARIABLES = ["growth", "income", "wage", "trade"]


def hand_panel() -> xt.PanelData:
    """Three units, two periods; the means of a are 1, 2, 3 and of b are 30, 20, 10."""
    rows = []
    for unit, (a, b) in zip("ABC", ((1.0, 30.0), (2.0, 20.0), (3.0, 10.0)), strict=True):
        rows += [(unit, 1, a - 1, b - 5), (unit, 2, a + 1, b + 5)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "a", "b"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.parallel_coordinates(PANEL, VARIABLES).names == tuple(VARIABLES)
    assert "parallel_coordinates" in data.computation_names()


def test_the_standardised_means_are_written_by_hand() -> None:
    result = data.parallel_coordinates(hand_panel(), ["a", "b"])
    assert result.labels.tolist() == ["A", "B", "C"] and result.mean.tolist() == [
        [1.0, 30.0],
        [2.0, 20.0],
        [3.0, 10.0],
    ]
    assert result.centre.tolist() == [2.0, 20.0] and result.spread.tolist() == [1.0, 10.0]
    assert result.z.tolist() == [[-1.0, 1.0], [0.0, 0.0], [1.0, -1.0]]
    assert result.n_units.tolist() == [3, 3]


def test_the_means_and_the_standardisation_are_those_of_pandas() -> None:
    result = data.parallel_coordinates(PANEL, VARIABLES, sample=60)
    means = PANEL.frame.groupby("country")[VARIABLES].mean()
    expected = (means - means.mean()) / means.std(ddof=1)
    np.testing.assert_allclose(result.z, expected.loc[result.labels].to_numpy())
    assert result.mean.shape == (60, 4)


def test_a_sample_is_drawn_but_the_standardisation_uses_every_unit() -> None:
    sampled = data.parallel_coordinates(PANEL, VARIABLES, sample=10)
    assert sampled.selection.n_shown == 10 and DEFAULT_SAMPLE == 40
    full = data.parallel_coordinates(PANEL, VARIABLES, sample=60)
    np.testing.assert_allclose(sampled.centre, full.centre)
    np.testing.assert_allclose(sampled.spread, full.spread)
    assert data.parallel_coordinates(PANEL, VARIABLES).selection.n_shown == DEFAULT_SAMPLE


def test_a_unit_without_a_value_has_no_point_on_that_variable() -> None:
    rows = [("A", 1, 1.0, np.nan), ("A", 2, 2.0, np.nan), ("B", 1, 3.0, 5.0), ("C", 1, 5.0, 7.0)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "a", "b"]), "id", "t")
    result = data.parallel_coordinates(panel, ["a", "b"])
    assert np.isnan(result.z[0, 1]) and result.n_units.tolist() == [3, 2]


def test_named_units_and_a_time_window_are_used() -> None:
    named = data.parallel_coordinates(PANEL, VARIABLES, units=["C03", "C17"])
    assert named.labels.tolist() == ["C03", "C17"]
    narrow = data.parallel_coordinates(PANEL, VARIABLES, time=(2000, 2003), sample=60)
    assert not np.allclose(narrow.mean, data.parallel_coordinates(PANEL, VARIABLES, sample=60).mean)


def test_the_frame_has_a_row_per_unit() -> None:
    frame = data.parallel_coordinates(hand_panel(), ["a", "b"]).to_frame()
    assert frame.index.tolist() == ["A", "B", "C"] and frame.columns.tolist() == ["a", "b"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give at least two variables to compare"):
        data.parallel_coordinates(PANEL, ["growth"])
    with pytest.raises(VizError, match="donnez au moins deux variables"):
        data.parallel_coordinates(PANEL, ["growth"], lang="fr")
    flat = xt.xtset(
        pd.DataFrame(
            {"id": [1, 1, 2, 2, 3, 3], "t": [1, 2] * 3, "a": [1.0, 3, 2, 2, 5, 1], "b": 5.0}
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="the variable 'b' has the same mean in every unit"):
        data.parallel_coordinates(flat, ["a", "b"])
