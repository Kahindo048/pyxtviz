"""The interactive figure ``event_coverage``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_step_curve_is_the_share_of_treated_units_observed_at_each_step() -> None:
    fig = xv.interactive.event_coverage(PANEL, indicator="reform")
    data = xv.data.event_coverage(PANEL, indicator="reform")
    (curve,) = fig.data
    np.testing.assert_allclose(curve.x, data.steps)
    np.testing.assert_allclose(curve.y, data.share)
    np.testing.assert_array_equal(curve.customdata, data.count)
    assert curve.line.shape == "hvh" and curve.fill == "tozeroy"


def test_the_window_that_keeps_enough_units_is_shaded_and_the_event_is_marked() -> None:
    fig = xv.interactive.event_coverage(PANEL, indicator="reform")
    data = xv.data.event_coverage(PANEL, indicator="reform")
    zone = [s for s in fig.layout.shapes if s.type == "rect"]
    if data.window is None:
        assert not zone
    else:
        assert (zone[0].x0, zone[0].x1) == (data.window[0] - 0.5, data.window[1] + 0.5)
    assert any(s.type == "line" and s.x0 == 0 for s in fig.layout.shapes)


def test_the_axis_is_in_percent_and_the_notes_are_written() -> None:
    fig = xv.interactive.event_coverage(PANEL, indicator="reform")
    assert fig.layout.yaxis.tickformat == ".0%" and tuple(fig.layout.yaxis.range) == (0, 1.18)
    assert len(fig.layout.annotations) == 2


def test_a_required_share_that_is_not_a_proportion_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.event_coverage(PANEL, indicator="reform", required=1.5)
