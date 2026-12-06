"""The interactive figure ``caterpillar_units``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_is_a_point_at_its_mean_with_its_interval() -> None:
    fig = xv.interactive.caterpillar_units(PANEL, "growth")
    data = xv.data.caterpillar_units(PANEL, "growth")
    (trace,) = fig.data
    np.testing.assert_allclose(trace.x, data.mean)
    np.testing.assert_allclose(trace.y, np.arange(data.order.size))
    known = np.isfinite(data.low)
    np.testing.assert_allclose(
        np.asarray(trace.error_x.array)[known], (data.high - data.mean)[known]
    )
    assert list(trace.text) == [str(u) for u in data.labels]


def test_the_highest_mean_is_on_top_and_the_overall_mean_is_marked() -> None:
    fig = xv.interactive.caterpillar_units(PANEL, "growth")
    data = xv.data.caterpillar_units(PANEL, "growth")
    assert tuple(fig.layout.yaxis.range)[0] > tuple(fig.layout.yaxis.range)[1]  # reversed
    assert [s.x0 for s in fig.layout.shapes] == [pytest.approx(data.overall_mean)]
    assert np.all(np.diff(data.mean) <= 1e-12)


def test_the_highlighted_units_have_their_own_colour_and_name() -> None:
    fig = xv.interactive.caterpillar_units(PANEL, "growth", highlight=["C03", "C17"])
    named = [t for t in fig.data if t.name]
    assert sorted(t.name for t in named) == ["C03", "C17"]
    assert len({t.marker.color for t in fig.data}) == 3


def test_many_units_are_not_all_named_on_the_axis() -> None:
    wide = synthetic_panel(60, 8, drop=0.0)
    fig = xv.interactive.caterpillar_units(wide, "growth", highlight=["C03"])
    assert list(fig.layout.yaxis.ticktext) == ["C03"]
    few = xv.interactive.caterpillar_units(PANEL, "growth", sample=10)
    assert len(few.layout.yaxis.ticktext) == 10
