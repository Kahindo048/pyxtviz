"""The interactive figure ``growth_distribution``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_period_has_a_box_with_the_quartiles_and_the_whiskers_of_the_computation() -> None:
    fig = xv.interactive.growth_distribution(PANEL, "output")
    data = xv.data.growth_distribution(PANEL, "output")
    box = fig.data[0]
    assert box.type == "box"
    np.testing.assert_allclose(box.q1, data.q1)
    np.testing.assert_allclose(box.median, data.median)
    np.testing.assert_allclose(box.q3, data.q3)
    np.testing.assert_allclose(box.lowerfence, data.p05)
    np.testing.assert_allclose(box.upperfence, data.p95)


def test_the_outside_values_are_points_and_are_counted_in_the_note() -> None:
    fig = xv.interactive.growth_distribution(PANEL, "output")
    data = xv.data.growth_distribution(PANEL, "output")
    points = fig.data[1]
    assert len(points.y) == data.n_outliers
    assert any(str(data.n_outliers) in a.text for a in fig.layout.annotations)


def test_zero_growth_is_marked_and_the_log_option_changes_the_axis_title() -> None:
    fig = xv.interactive.growth_distribution(PANEL, "output")
    assert [s.y0 for s in fig.layout.shapes] == [0.0]
    assert fig.layout.yaxis.title.text == "Growth rate"
    log = xv.interactive.growth_distribution(PANEL, "output", log=True)
    assert log.layout.yaxis.title.text == "Log growth"


def test_the_number_of_periods_is_in_the_title() -> None:
    data = xv.data.growth_distribution(PANEL, "output", periods=2)
    fig = xv.interactive.growth_distribution(PANEL, "output", periods=2)
    assert data.periods == 2 and "2" in fig.layout.title.text
