"""Overall, between and within correlations: by hand, and against ``pyxtpanel.xtcorr``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import unbalanced_panel
from pyxtviz.data._correlations import KINDS, correlation_matrices, pearson


def two_units() -> xt.PanelData:
    """A: x = y = 1, 2, 3; B: x = 4, 5, 6 and y = 6, 5, 4; ``c`` is constant."""
    frame = pd.DataFrame(
        {
            "id": ["A"] * 3 + ["B"] * 3,
            "t": [1, 2, 3] * 2,
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "y": [1.0, 2.0, 3.0, 6.0, 5.0, 4.0],
            "c": [7.0] * 6,
        }
    )
    return xt.xtset(frame, "id", "t")


def matrices(panel: xt.PanelData, names: list[str]):  # type: ignore[no-untyped-def]
    arrays = panel.arrays(names)
    return correlation_matrices(tuple(names), arrays.values, arrays.unit_of_row, arrays.n_units)


def test_the_three_correlations_of_two_units_are_computed_by_hand() -> None:
    result = matrices(two_units(), ["x", "y"])
    assert result.corr["overall"][0, 1] == pytest.approx(13.5 / 17.5)  # 0.7714
    assert result.corr["between"][0, 1] == pytest.approx(1.0)  # the unit means are (2, 2), (5, 5)
    assert result.corr["within"][0, 1] == pytest.approx(0.0, abs=1e-12)  # A rises, B falls
    assert result.n["overall"][0, 1] == 6 and result.n["between"][0, 1] == 2


def test_the_matrices_are_symmetric_with_ones_on_the_diagonal_of_varying_variables() -> None:
    result = matrices(two_units(), ["x", "y"])
    for kind in KINDS:
        np.testing.assert_allclose(result.corr[kind], result.corr[kind].T)
        np.testing.assert_allclose(np.diag(result.corr[kind]), [1.0, 1.0])


def test_a_constant_variable_has_no_correlation_not_a_rounding_error() -> None:
    result = matrices(two_units(), ["x", "c"])
    assert np.isnan(result.corr["overall"][0, 1]) and np.isnan(result.corr["overall"][1, 1])
    assert np.isnan(result.corr["within"][0, 1])


def test_pearson_needs_two_points_and_a_varying_sample() -> None:
    assert np.isnan(pearson(np.array([1.0]), np.array([2.0])))
    assert np.isnan(pearson(np.array([1.0, 1.0]), np.array([2.0, 3.0])))
    assert pearson(np.array([1.0, 2.0, 3.0]), np.array([2.0, 4.0, 6.0])) == pytest.approx(1.0)


@pytest.mark.parametrize("which", ["unbalanced", "gallery"])
def test_the_matrices_are_those_of_xtcorr_of_pyxtpanel(which: str) -> None:
    panel, names = {
        "unbalanced": (unbalanced_panel(), ["x", "z", "d"]),
        "gallery": (
            xt.xtset(galerie.gallery_panel(), "country", "year"),
            ["growth", "income", "regime", "wage", "trade"],
        ),
    }[which]
    ours, theirs = matrices(panel, names), panel.xtcorr(names)
    for kind in KINDS:
        np.testing.assert_allclose(ours.corr[kind], theirs.corr[kind].to_numpy(), equal_nan=True)
        np.testing.assert_allclose(ours.n[kind], theirs.n[kind].to_numpy())
