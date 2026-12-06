"""The interactive figure ``duration_hist``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_left_panel_stacks_the_complete_and_the_cut_spells() -> None:
    fig = xv.interactive.duration_hist(PANEL, "regime")
    data = xv.data.duration_hist(PANEL, "regime")
    complete, cut = [t for t in fig.data if t.type == "bar"]
    np.testing.assert_allclose(complete.y, data.complete)
    np.testing.assert_allclose(cut.y, data.cut)
    assert fig.layout.barmode == "stack"
    centre = data.bin_start + (data.bin_width - 1) / 2
    np.testing.assert_allclose(complete.x, centre)


def test_the_right_panel_is_the_survival_curve_from_100_percent() -> None:
    fig = xv.interactive.duration_hist(PANEL, "regime")
    data = xv.data.duration_hist(PANEL, "regime")
    curve = next(t for t in fig.data if t.type == "scatter")
    assert curve.line.shape == "hv" and curve.fill == "tozeroy"
    assert curve.y[0] == 1.0 and curve.x[0] == 0
    np.testing.assert_allclose(curve.y[1:], data.survival)
    assert tuple(fig.layout.yaxis2.range) == (0, 1.05) and fig.layout.yaxis2.tickformat == ".0%"


def test_the_median_is_marked_and_said_or_its_absence_is_said() -> None:
    fig = xv.interactive.duration_hist(PANEL, "regime")
    data = xv.data.duration_hist(PANEL, "regime")
    marks = [s.x0 for s in fig.layout.shapes if s.line.dash == "dot" and s.x0 == s.x1]
    assert (marks == [pytest.approx(data.median)]) if np.isfinite(data.median) else (marks == [])
    assert len(fig.layout.annotations) == 3  # the two titles and the median


def test_a_variable_that_is_not_a_state_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.duration_hist(PANEL, "growth")
