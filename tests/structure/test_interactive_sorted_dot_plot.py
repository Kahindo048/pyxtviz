"""The interactive figure ``sorted_dot_plot``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_has_a_hollow_dot_at_its_start_and_a_full_one_at_its_end() -> None:
    fig = xv.interactive.sorted_dot_plot(PANEL, "output")
    data = xv.data.sorted_dot_plot(PANEL, "output")
    starts, ends = [t for t in fig.data if t.mode == "markers"]
    assert starts.marker.color == get_theme("paper").background
    np.testing.assert_allclose(starts.x, data.start)
    np.testing.assert_allclose(ends.x, data.end)
    assert list(ends.text) == [str(u) for u in data.labels]


def test_a_unit_that_rose_and_one_that_fell_have_two_colours_and_two_keys() -> None:
    fig = xv.interactive.sorted_dot_plot(PANEL, "output")
    data = xv.data.sorted_dot_plot(PANEL, "output")
    segments = [t for t in fig.data if t.mode == "lines"]
    assert len(segments) == 2 and fig.layout.showlegend is True
    assert segments[0].line.color != segments[1].line.color
    rose = segments[0].x
    assert len([v for v in rose if v is not None]) == 2 * int(np.sum(data.change >= 0))


def test_the_first_row_is_on_top_and_the_highlighted_units_are_in_colour() -> None:
    fig = xv.interactive.sorted_dot_plot(PANEL, "output", highlight=["C03"])
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]
    coloured = [t for t in fig.layout.yaxis.ticktext if "<b>" in t]
    assert len(coloured) == 1 and "C03" in coloured[0]


def test_the_note_says_which_periods_are_compared() -> None:
    fig = xv.interactive.sorted_dot_plot(PANEL, "output")
    data = xv.data.sorted_dot_plot(PANEL, "output")
    first, last = PANEL.calendar.labels(data.positions)
    assert any(str(first) in a.text and str(last) in a.text for a in fig.layout.annotations)
