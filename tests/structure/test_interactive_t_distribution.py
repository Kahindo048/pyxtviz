"""The interactive figure ``t_distribution``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_units_by_number_of_periods_observed() -> None:
    fig = xv.interactive.t_distribution(PANEL)
    data = xv.data.t_distribution(PANEL)
    bars = fig.data[0]
    np.testing.assert_array_equal(bars.x, data.observed)
    np.testing.assert_array_equal(bars.y, data.units)


def test_the_full_length_and_the_mean_are_marked() -> None:
    fig = xv.interactive.t_distribution(PANEL)
    data = xv.data.t_distribution(PANEL)
    positions = sorted(s.x0 for s in fig.layout.shapes)
    assert positions == sorted([float(data.n_periods), float(data.t_mean)])
    dashes = {s.x0: s.line.dash for s in fig.layout.shapes}
    assert dashes[float(data.n_periods)] == "dash" and dashes[float(data.t_mean)] == "dot"


def test_a_balanced_panel_has_one_mark_and_a_title_that_says_so() -> None:
    fig = xv.interactive.t_distribution(synthetic_panel(10, 6))
    assert len(fig.layout.shapes) == 1
    assert fig.layout.title.text == "Balanced panel: all 10 units are observed in all 6 periods"


def test_the_measures_of_balance_are_written_and_room_is_left_for_the_notes() -> None:
    fig = xv.interactive.t_distribution(PANEL)
    data = xv.data.t_distribution(PANEL)
    assert any(f"{100.0 * data.fill_rate:.0f} %" in a.text for a in fig.layout.annotations)
    assert fig.layout.yaxis.range[1] == pytest.approx(float(np.max(data.units)) * 1.5)
