"""The interactive figure ``residual_acf``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_panel_for_the_levels_and_one_for_the_differences() -> None:
    fig = xv.interactive.residual_acf(PANEL, "growth")
    data = xv.data.residual_acf(PANEL, "growth")
    bars = [t for t in fig.data if t.type == "bar"]
    assert len(bars) == 2
    np.testing.assert_allclose(bars[0].y, np.nan_to_num(data.levels.overall))
    np.testing.assert_allclose(bars[1].y, np.nan_to_num(data.differences.overall))
    np.testing.assert_allclose(bars[0].x, data.levels.lags)
    assert fig.layout.yaxis2.matches == "y"


def test_the_band_of_each_panel_is_its_noise_level() -> None:
    fig = xv.interactive.residual_acf(PANEL, "growth")
    data = xv.data.residual_acf(PANEL, "growth")
    edges = [
        t for t in fig.data if t.type == "scatter" and t.mode == "lines" and t.line.dash is None
    ]
    np.testing.assert_allclose(edges[0].y, data.levels.band)
    np.testing.assert_allclose(edges[2].y, data.differences.band)


def test_the_expected_first_autocorrelation_of_the_differences_is_marked() -> None:
    fig = xv.interactive.residual_acf(PANEL, "growth")
    mark = next(t for t in fig.data if t.type == "scatter" and t.line.dash == "dot")
    assert list(mark.y) == [-0.5, -0.5] and list(mark.x) == [0.55, 1.45]
    assert any(a.xref == "x2" and a.y == -0.5 for a in fig.layout.annotations)


def test_the_title_gives_the_test_of_the_slope_and_the_corner_its_value() -> None:
    fig = xv.interactive.residual_acf(PANEL, "growth")
    data = xv.data.residual_acf(PANEL, "growth")
    assert f"F(1, {data.test.n_units - 1}) = {data.test.statistic:.2f}" in fig.layout.title.text
    assert any(f"slope {data.test.slope:.2f}" in a.text for a in fig.layout.annotations)
