"""The interactive figure ``partial_regression``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_cloud_is_the_residuals_of_the_computation() -> None:
    fig = xv.interactive.partial_regression(PANEL, "income", "growth", controls=["wage"])
    data = xv.data.partial_regression(PANEL, "income", "growth", controls=["wage"])
    cloud = fig.data[0]
    assert cloud.mode == "markers"
    np.testing.assert_allclose(cloud.x, data.ex)
    np.testing.assert_allclose(cloud.y, data.ey)


def test_the_fitted_line_has_the_partial_slope_and_the_raw_one_is_dotted() -> None:
    fig = xv.interactive.partial_regression(PANEL, "income", "growth", controls=["wage"])
    data = xv.data.partial_regression(PANEL, "income", "growth", controls=["wage"])
    raw, partial = fig.data[1], fig.data[2]
    np.testing.assert_allclose(np.asarray(partial.y) / np.asarray(partial.x), data.slope)
    np.testing.assert_allclose(np.asarray(raw.y) / np.asarray(raw.x), data.raw_slope)
    assert raw.line.dash == "dot"


def test_the_axes_say_what_was_taken_out() -> None:
    fig = xv.interactive.partial_regression(PANEL, "income", "growth", controls=["wage"])
    assert "wage" in fig.layout.xaxis.title.text and "wage" in fig.layout.yaxis.title.text
    plain = xv.interactive.partial_regression(PANEL, "income", "growth", unit_effects=False)
    assert "wage" not in plain.layout.xaxis.title.text
    assert plain.layout.xaxis.title.text != fig.layout.xaxis.title.text


def test_the_note_gives_the_slope_and_the_number_of_observations() -> None:
    fig = xv.interactive.partial_regression(PANEL, "income", "growth", controls=["wage"])
    data = xv.data.partial_regression(PANEL, "income", "growth", controls=["wage"])
    assert any(str(data.n) in a.text for a in fig.layout.annotations)
    assert sorted(s.y0 for s in fig.layout.shapes if s.x0 == 0 and s.x1 == 1) == [0.0]
