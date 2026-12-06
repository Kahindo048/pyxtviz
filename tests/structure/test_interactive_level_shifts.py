"""The interactive figure ``level_shifts``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_share_of_the_total_movement_of_each_unit() -> None:
    fig = xv.interactive.level_shifts(PANEL, "growth")
    data = xv.data.level_shifts(PANEL, "growth")
    bars = fig.data[0]
    np.testing.assert_allclose(bars.x, 100 * data.share)
    assert list(bars.customdata) == [str(u) for u in data.share_labels]
    assert len(set(bars.marker.color)) <= 2


def test_the_influential_units_have_their_own_colour() -> None:
    fig = xv.interactive.level_shifts(PANEL, "growth", influence=1.0)
    data = xv.data.level_shifts(PANEL, "growth", influence=1.0)
    colours = np.asarray(fig.data[0].marker.color)
    flagged = np.asarray(data.influential, dtype=bool)
    assert flagged.any()
    assert len(set(colours[flagged])) == 1
    assert set(colours[flagged]).isdisjoint(set(colours[~flagged]))


def test_the_even_share_is_marked_and_the_shifts_are_stems_with_their_period() -> None:
    fig = xv.interactive.level_shifts(PANEL, "growth", threshold=1.2)
    data = xv.data.level_shifts(PANEL, "growth", threshold=1.2)
    even = [s for s in fig.layout.shapes if s.line.dash == "dot"]
    assert even and even[0].x0 == pytest.approx(100.0 / data.n_scored)
    points = next(t for t in fig.data if getattr(t, "mode", None) == "markers+text")
    np.testing.assert_allclose(points.x, data.shift)
    assert list(points.text) == [str(p) for p in PANEL.calendar.labels(data.shift_period)]


def test_when_nothing_is_flagged_the_right_panel_says_so() -> None:
    fig = xv.interactive.level_shifts(PANEL, "growth", threshold=50.0)
    data = xv.data.level_shifts(PANEL, "growth", threshold=50.0)
    assert data.shift.size == 0 and len(fig.data) == 1
    assert any("50" in a.text for a in fig.layout.annotations)
