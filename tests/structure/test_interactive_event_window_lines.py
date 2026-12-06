"""The interactive figure ``event_window_lines``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_mean_line_is_the_mean_of_the_treated_units_at_each_step() -> None:
    fig = xv.interactive.event_window_lines(PANEL, "income", indicator="reform")
    data = xv.data.event_window_lines(PANEL, "income", indicator="reform")
    mean = fig.data[-1]
    np.testing.assert_allclose(mean.x, data.steps)
    np.testing.assert_allclose(mean.y, data.mean)
    assert mean.line.width == 3


def test_the_other_units_are_one_grey_trace_with_their_name_on_each_point() -> None:
    fig = xv.interactive.event_window_lines(PANEL, "income", indicator="reform")
    data = xv.data.event_window_lines(PANEL, "income", indicator="reform")
    grey = fig.data[0]
    assert grey.line.color == get_theme("paper").grey
    assert grey.x.count(None) == len(data.lines)
    assert set(grey.text) - {str(line.label) for line in data.lines} == set()


def test_a_highlighted_unit_is_named_and_the_event_is_marked() -> None:
    fig = xv.interactive.event_window_lines(PANEL, "income", indicator="reform", highlight=["C03"])
    named = [t for t in fig.data if t.name == "C03"]
    assert len(named) == 1
    assert [s.x0 for s in fig.layout.shapes if s.x0 == s.x1] == [0.0]
    assert "C03" in {a.text for a in fig.layout.annotations}


def test_a_rebased_figure_has_a_line_at_zero() -> None:
    plain = xv.interactive.event_window_lines(PANEL, "income", indicator="reform")
    rebased = xv.interactive.event_window_lines(PANEL, "income", indicator="reform", rebase=True)
    assert len(rebased.layout.shapes) == len(plain.layout.shapes) + 1
    assert any(s.y0 == 0.0 for s in rebased.layout.shapes if s.y0 == s.y1)
