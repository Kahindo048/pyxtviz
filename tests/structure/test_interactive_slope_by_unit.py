"""The interactive figure ``slope_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_histogram_of_the_slopes_of_the_units() -> None:
    fig = xv.interactive.slope_by_unit(PANEL, "income", "growth")
    data = xv.data.slope_by_unit(PANEL, "income", "growth")
    (bars,) = fig.data
    np.testing.assert_allclose(bars.x, data.edges[:-1])
    np.testing.assert_allclose(bars.y, data.counts)
    np.testing.assert_allclose(bars.width, np.diff(data.edges))
    np.testing.assert_allclose(bars.customdata, data.edges[1:])
    assert fig.layout.bargap == 0


def test_the_median_the_within_and_the_pooled_slopes_are_marked() -> None:
    fig = xv.interactive.slope_by_unit(PANEL, "income", "growth")
    data = xv.data.slope_by_unit(PANEL, "income", "growth")
    marks = {s.line.dash: s.x0 for s in fig.layout.shapes}
    assert marks["solid"] == pytest.approx(data.median)
    assert marks["dash"] == pytest.approx(data.within)
    assert marks["dot"] == pytest.approx(data.pooled)


def test_the_note_says_the_lines_and_the_number_of_units_on_two_lines() -> None:
    fig = xv.interactive.slope_by_unit(PANEL, "income", "growth")
    data = xv.data.slope_by_unit(PANEL, "income", "growth")
    (note,) = fig.layout.annotations
    assert "<br>" in note.text and str(data.n_units) in note.text
    assert "income" in fig.layout.xaxis.title.text and "growth" in fig.layout.xaxis.title.text
