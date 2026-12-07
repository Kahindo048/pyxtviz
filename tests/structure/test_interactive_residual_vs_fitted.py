"""The interactive figure ``residual_vs_fitted``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_cloud_is_the_residuals_against_the_fitted_values() -> None:
    fig = xv.interactive.residual_vs_fitted(PANEL, "income", "growth")
    data = xv.data.residual_vs_fitted(PANEL, "income", "growth")
    cloud = fig.data[0]
    assert cloud.mode == "markers"
    np.testing.assert_allclose(cloud.x, data.x)
    np.testing.assert_allclose(cloud.y, data.y)


def test_the_bins_are_points_with_an_interval_of_196_se_and_a_band_of_one_sd() -> None:
    fig = xv.interactive.residual_vs_fitted(PANEL, "income", "growth")
    data = xv.data.residual_vs_fitted(PANEL, "income", "growth")
    bins = next(t for t in fig.data if t.error_y.array is not None)
    np.testing.assert_allclose(bins.x, data.bin_x)
    np.testing.assert_allclose(bins.y, data.bin_mean)
    known = np.isfinite(data.bin_se)
    np.testing.assert_allclose(np.asarray(bins.error_y.array)[known], 1.96 * data.bin_se[known])
    upper = next(t for t in fig.data if getattr(t, "fill", None) is None and t.mode == "lines")
    ok = np.isfinite(data.bin_sd)
    np.testing.assert_allclose(upper.y, (data.bin_mean + data.bin_sd)[ok])


def test_zero_is_marked_and_the_axes_are_named() -> None:
    fig = xv.interactive.residual_vs_fitted(PANEL, "income", "growth")
    assert any(s.y0 == s.y1 == 0.0 for s in fig.layout.shapes)
    assert "income" in fig.layout.xaxis.title.text and "growth" in fig.layout.yaxis.title.text


def test_the_note_gives_the_number_of_bins() -> None:
    fig = xv.interactive.residual_vs_fitted(PANEL, "income", "growth", bins=8)
    data = xv.data.residual_vs_fitted(PANEL, "income", "growth", bins=8)
    assert data.bin_n.size == 8
    assert any("8" in a.text for a in fig.layout.annotations)
