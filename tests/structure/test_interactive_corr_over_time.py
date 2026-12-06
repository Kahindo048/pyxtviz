"""The interactive figure ``corr_over_time``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_points_are_the_correlation_of_each_period_with_its_interval() -> None:
    fig = xv.interactive.corr_over_time(PANEL, "income", "growth")
    data = xv.data.corr_over_time(PANEL, "income", "growth")
    (trace,) = fig.data
    np.testing.assert_allclose(trace.y, data.r)
    known = np.isfinite(data.low)
    np.testing.assert_allclose(np.asarray(trace.error_y.array)[known], (data.high - data.r)[known])
    np.testing.assert_allclose(
        np.asarray(trace.error_y.arrayminus)[known], (data.r - data.low)[known]
    )
    assert trace.error_y.symmetric is False


def test_zero_and_the_overall_correlation_are_marked() -> None:
    fig = xv.interactive.corr_over_time(PANEL, "income", "growth")
    data = xv.data.corr_over_time(PANEL, "income", "growth")
    assert sorted(s.y0 for s in fig.layout.shapes) == sorted([0.0, float(data.overall)])
    assert tuple(fig.layout.yaxis.range) == (-1.05, 1.05)


def test_the_note_gives_the_level_and_the_axes_are_named() -> None:
    fig = xv.interactive.corr_over_time(PANEL, "income", "growth", level=0.9)
    assert any("90" in a.text for a in fig.layout.annotations)
    assert fig.layout.xaxis.title.text == "year"
    assert "income" in fig.layout.title.text and "growth" in fig.layout.title.text


def test_a_level_that_is_not_a_probability_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.corr_over_time(PANEL, "income", "growth", level=1.5)
    with pytest.raises(VizError):
        xv.interactive.corr_over_time(PANEL, "income")
