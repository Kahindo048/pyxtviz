"""The interactive figure ``units_timeline``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_there_is_one_bar_per_run_of_consecutive_periods() -> None:
    fig = xv.interactive.units_timeline(PANEL)
    data = xv.data.units_timeline(PANEL)
    (bars,) = fig.data
    assert len(bars.y) == data.segment_row.size
    first_year = int(PANEL.calendar.labels([0])[0])
    np.testing.assert_array_equal(np.asarray(bars.base) - first_year, data.segment_start)
    np.testing.assert_array_equal(np.asarray(bars.x), data.segment_length)  # one period is one year
    assert [bars.y[i] for i in range(len(bars.y))] == [
        str(data.labels[r]) for r in data.segment_row
    ]


def test_a_bar_starts_at_its_first_period_and_runs_to_the_end_of_its_last() -> None:
    (bars,) = xv.interactive.units_timeline(PANEL).data
    data = xv.data.units_timeline(PANEL)
    last = data.segment_start + data.segment_length - 1
    labels = np.asarray(bars.customdata)
    assert list(labels[:, 0]) == [str(p) for p in PANEL.calendar.labels(data.segment_start)]
    assert list(labels[:, 1]) == [str(p) for p in PANEL.calendar.labels(last)]
    assert np.all(np.asarray(bars.x) >= 1)


def test_the_units_are_in_the_order_of_the_computation_the_first_to_enter_on_top() -> None:
    fig = xv.interactive.units_timeline(PANEL)
    data = xv.data.units_timeline(PANEL)
    assert list(fig.layout.yaxis.categoryarray) == [str(u) for u in data.labels]
    assert fig.layout.yaxis.autorange == "reversed"


def test_a_highlighted_unit_is_in_colour_the_others_in_the_first_colour_of_the_theme() -> None:
    fig = xv.interactive.units_timeline(PANEL, highlight=["C03"])
    data = xv.data.units_timeline(PANEL, highlight=["C03"])
    colours = np.asarray(fig.data[0].marker.color)
    row = [str(u) for u in data.labels].index("C03")
    chosen = colours[data.segment_row == row]
    assert len(set(colours)) == 2 and set(chosen) == {colours[data.segment_row == row][0]}
    assert chosen[0] != get_theme("paper").colors[0]


def test_the_units_are_named_up_to_forty_and_the_sample_is_announced() -> None:
    fig = xv.interactive.units_timeline(PANEL)
    assert len(fig.layout.yaxis.tickvals) == 30
    panel = synthetic_panel(200, 12)
    big = xv.interactive.units_timeline(panel, sample=60, seed=2, highlight=["C03"])
    assert list(big.layout.yaxis.tickvals) == ["C03"]
    # the unit in colour is added to the sample
    shown = xv.data.units_timeline(panel, sample=60, seed=2, highlight=["C03"]).n_units
    assert f"{shown} of 200 units (seed 2)" in [a.text for a in big.layout.annotations]
    assert fig.layout.title.text == "Observed life of the units"
