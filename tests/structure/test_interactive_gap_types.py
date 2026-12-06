"""The interactive figure ``gap_types``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_percentage_of_units_of_each_type() -> None:
    fig = xv.interactive.gap_types(PANEL)
    data = xv.data.gap_types(PANEL)
    bars = fig.data[0]
    np.testing.assert_allclose(bars.x, 100.0 * data.share)
    assert len(bars.y) == len(data.types) and fig.layout.yaxis.autorange == "reversed"
    assert all("%" in t or "unit" in t for t in bars.text)


def test_the_complete_units_are_grey_and_the_others_in_colour() -> None:
    fig = xv.interactive.gap_types(PANEL)
    colours = fig.data[0].marker.color
    assert colours[0] == get_theme("paper").grey
    assert len(set(colours[1:])) == 1 and colours[1] != colours[0]


def test_the_lengths_of_the_gaps_are_counted_in_the_second_panel() -> None:
    fig = xv.interactive.gap_types(PANEL)
    data = xv.data.gap_types(PANEL)
    gaps = fig.data[1]
    np.testing.assert_array_equal(gaps.x, data.gap_lengths)
    np.testing.assert_array_equal(gaps.y, data.gap_counts)


def test_a_panel_without_gaps_says_so_instead_of_drawing_an_empty_panel() -> None:
    fig = xv.interactive.gap_types(synthetic_panel(10, 6))
    assert len(fig.data) == 1
    assert "No internal gap" in [a.text for a in fig.layout.annotations]


def test_the_title_counts_the_incomplete_units() -> None:
    data = xv.data.gap_types(PANEL)
    fig = xv.interactive.gap_types(PANEL)
    assert str(data.n_units - data.n_complete) in fig.layout.title.text
