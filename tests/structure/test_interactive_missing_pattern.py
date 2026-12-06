"""The interactive figure ``missing_pattern``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "wage", "trade"]


def test_the_bars_are_the_rows_of_each_pattern_of_missing_values() -> None:
    fig = xv.interactive.missing_pattern(PANEL, VARIABLES)
    data = xv.data.missing_pattern(PANEL, VARIABLES)
    bars = fig.data[0]
    np.testing.assert_array_equal(bars.y, data.counts)
    assert list(bars.text) == [str(int(c)) for c in data.counts]


def test_the_matrix_marks_the_variables_missing_in_each_pattern() -> None:
    fig = xv.interactive.missing_pattern(PANEL, VARIABLES)
    data = xv.data.missing_pattern(PANEL, VARIABLES)
    marks = next(t for t in fig.data if t.marker.color == get_theme("paper").ink)
    assert len(marks.x) == int(np.sum(data.patterns))
    assert set(marks.text) <= set(data.names)


def test_the_side_bars_count_the_missing_values_of_each_variable() -> None:
    fig = xv.interactive.missing_pattern(PANEL, VARIABLES)
    data = xv.data.missing_pattern(PANEL, VARIABLES)
    side = fig.data[-1]
    assert side.orientation == "h"
    np.testing.assert_array_equal(side.x, data.n_missing)
    assert list(fig.layout.yaxis3.ticktext or fig.layout.yaxis2.ticktext) == list(data.names)


def test_the_note_counts_the_complete_rows() -> None:
    fig = xv.interactive.missing_pattern(PANEL, VARIABLES)
    data = xv.data.missing_pattern(PANEL, VARIABLES)
    assert any(
        str(data.n_complete) in a.text and str(data.n_rows) in a.text
        for a in fig.layout.annotations
    )


def test_a_panel_with_nothing_missing_says_so() -> None:
    fig = xv.interactive.missing_pattern(synthetic_panel(10, 6), ["growth", "income"])
    assert not fig.data
    assert "growth" in " ".join(a.text for a in fig.layout.annotations)
