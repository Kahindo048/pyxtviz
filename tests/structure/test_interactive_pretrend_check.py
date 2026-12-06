"""The interactive figure ``pretrend_check``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_treated_the_control_and_the_gap_are_three_lines() -> None:
    fig = xv.interactive.pretrend_check(PANEL, "growth", indicator="reform")
    data = xv.data.pretrend_check(PANEL, "growth", indicator="reform")
    control, treated, gap = fig.data
    np.testing.assert_allclose(control.y, data.control_mean)
    np.testing.assert_allclose(treated.y, data.treated_mean)
    np.testing.assert_allclose(gap.y, data.gap)
    assert gap.line.dash == "dash" and control.line.color == get_theme("paper").grey


def test_the_periods_after_the_event_are_shaded_and_the_event_is_marked() -> None:
    fig = xv.interactive.pretrend_check(PANEL, "growth", indicator="reform")
    data = xv.data.pretrend_check(PANEL, "growth", indicator="reform")
    zone = next(s for s in fig.layout.shapes if s.type == "rect")
    assert (zone.x0, zone.x1) == (-0.5, data.steps[-1] + 0.5)
    assert any(s.x0 == s.x1 == -0.5 for s in fig.layout.shapes)
    assert any(s.y0 == s.y1 == 0.0 for s in fig.layout.shapes)


def test_the_lines_are_named_at_their_end_with_the_number_of_units() -> None:
    fig = xv.interactive.pretrend_check(PANEL, "growth", indicator="reform")
    data = xv.data.pretrend_check(PANEL, "growth", indicator="reform")
    texts = [a.text for a in fig.layout.annotations]
    assert any(str(data.n_treated) in t for t in texts)
    assert any(str(data.n_control) in t for t in texts)


def test_the_note_says_the_slope_of_the_gap_before_the_event() -> None:
    fig = xv.interactive.pretrend_check(PANEL, "growth", indicator="reform")
    data = xv.data.pretrend_check(PANEL, "growth", indicator="reform")
    assert np.isfinite(data.slope)
    note = fig.layout.annotations[-1].text
    assert f"{data.slope:.4f}" in note and f"{data.n_cohorts} cohorts" in note
