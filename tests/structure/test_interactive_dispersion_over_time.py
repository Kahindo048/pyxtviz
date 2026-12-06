"""The interactive figure ``dispersion_over_time``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_line_is_the_dispersion_of_each_period_and_starts_at_zero() -> None:
    fig = xv.interactive.dispersion_over_time(PANEL, "output")
    data = xv.data.dispersion_over_time(PANEL, "output")
    trace = fig.data[-1]
    np.testing.assert_allclose(np.asarray(trace.y, dtype=float), data.dispersion, equal_nan=True)
    assert fig.layout.yaxis.rangemode == "tozero" and trace.mode == "lines+markers"


def test_the_trend_line_is_the_one_of_the_computation() -> None:
    fig = xv.interactive.dispersion_over_time(PANEL, "output")
    data = xv.data.dispersion_over_time(PANEL, "output")
    trend = fig.data[0]
    ends = np.array([data.positions[0], data.positions[-1]])
    np.testing.assert_allclose(trend.y, data.intercept + data.slope * ends)
    assert trend.line.dash == "dash" and trend.hoverinfo == "skip"
    assert any("per period" in a.text or "%" in a.text for a in fig.layout.annotations)


def test_the_measure_is_named_on_the_axis_and_an_unknown_one_is_refused() -> None:
    sd = xv.interactive.dispersion_over_time(PANEL, "output", measure="sd")
    cv = xv.interactive.dispersion_over_time(PANEL, "output", measure="cv")
    assert sd.layout.yaxis.title.text == "Standard deviation"
    assert cv.layout.yaxis.title.text == "Coefficient of variation"
    with pytest.raises(VizError):
        xv.interactive.dispersion_over_time(PANEL, "output", measure="range")
