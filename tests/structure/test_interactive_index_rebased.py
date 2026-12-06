"""The interactive figure ``index_rebased``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_median_and_the_quartile_band_are_those_of_the_computation() -> None:
    fig = xv.interactive.index_rebased(PANEL, "output")
    data = xv.data.index_rebased(PANEL, "output")
    median = next(t for t in fig.data if t.name == "median")
    np.testing.assert_allclose(np.asarray(median.y, dtype=float), data.median, equal_nan=True)
    band = [t for t in fig.data if t.fill == "tonexty"]
    assert len(band) == 1
    np.testing.assert_allclose(np.asarray(band[0].y, dtype=float), data.q1, equal_nan=True)


def test_the_units_not_in_colour_are_one_grey_trace_that_names_the_unit_on_hover() -> None:
    fig = xv.interactive.index_rebased(PANEL, "output", sample=10, highlight=["C03"])
    grey = fig.data[0]
    assert grey.line.color == get_theme("paper").grey and "%{text}" in grey.hovertemplate
    named = {name for name in grey.text if name}
    assert grey.x.count(None) == len(named) and "C03" not in named  # one cut per grey unit


def test_a_highlighted_unit_is_in_colour_and_named_at_the_end_of_its_line() -> None:
    fig = xv.interactive.index_rebased(PANEL, "output", highlight=["C03", "C17"])
    coloured = {t.name for t in fig.data if t.name in ("C03", "C17")}
    assert coloured == {"C03", "C17"}
    assert {"C03", "C17"} <= {a.text for a in fig.layout.annotations}


def test_the_index_is_100_at_the_base_period_which_is_marked() -> None:
    fig = xv.interactive.index_rebased(PANEL, "output")
    data = xv.data.index_rebased(PANEL, "output")
    horizontal = [s for s in fig.layout.shapes if s.y0 == s.y1]
    assert [s.y0 for s in horizontal] == [100.0]
    base = PANEL.calendar.labels(np.array([data.base_position]))[0]
    assert str(base) in fig.layout.title.text
    assert len([s for s in fig.layout.shapes if s.x0 == s.x1]) == 1


def test_the_notes_count_the_units_that_have_a_base_and_the_sample() -> None:
    fig = xv.interactive.index_rebased(PANEL, "output", sample=10, seed=3)
    data = xv.data.index_rebased(PANEL, "output", sample=10, seed=3)
    texts = [a.text for a in fig.layout.annotations]
    assert "10 of 30 units (seed 3)" in texts
    assert any(str(data.n_with_base) in t for t in texts)
