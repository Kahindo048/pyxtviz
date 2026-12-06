"""The interactive figure ``within_scatter_binned``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_points_are_the_bins_with_their_interval_of_plus_or_minus_196_se() -> None:
    fig = xv.interactive.within_scatter_binned(PANEL, "income", "growth", bins=8)
    data = xv.data.within_scatter_binned(PANEL, "income", "growth", bins=8)
    points = next(t for t in fig.data if t.mode == "markers")
    np.testing.assert_allclose(points.x, data.x)
    np.testing.assert_allclose(points.y, data.y)
    known = np.isfinite(data.y_se)
    np.testing.assert_allclose(np.asarray(points.error_y.array)[known], 1.96 * data.y_se[known])
    np.testing.assert_array_equal(points.customdata, data.n)


def test_the_fitted_line_has_the_slope_of_the_computation() -> None:
    fig = xv.interactive.within_scatter_binned(PANEL, "income", "growth")
    data = xv.data.within_scatter_binned(PANEL, "income", "growth")
    line = next(t for t in fig.data if t.mode == "lines")
    slope = (line.y[1] - line.y[0]) / (line.x[1] - line.x[0])
    assert slope == pytest.approx(data.slope)
    assert line.line.color == get_theme("paper").ink


def test_the_note_gives_the_number_of_bins_and_the_axes_say_within() -> None:
    fig = xv.interactive.within_scatter_binned(PANEL, "income", "growth", bins=8)
    assert any("8" in a.text for a in fig.layout.annotations)
    assert "income" in fig.layout.xaxis.title.text and "growth" in fig.layout.yaxis.title.text


def test_a_number_of_bins_that_is_too_small_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.within_scatter_binned(PANEL, "income", "growth", bins=1)
