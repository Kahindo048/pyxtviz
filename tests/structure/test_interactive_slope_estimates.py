"""The interactive figure ``slope_estimates``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_is_a_point_at_its_slope_with_its_interval() -> None:
    fig = xv.interactive.slope_estimates(PANEL, "income", "growth")
    data = xv.data.slope_estimates(PANEL, "income", "growth")
    xs = np.concatenate([np.asarray(t.x) for t in fig.data])
    assert xs.size == data.slope.size
    assert sorted(xs) == pytest.approx(sorted(data.slope))
    assert sorted(t for trace in fig.data for t in trace.text) == sorted(
        str(u) for u in data.labels
    )


def test_the_units_that_differ_from_the_common_slope_have_the_second_colour() -> None:
    fig = xv.interactive.slope_estimates(PANEL, "income", "growth")
    data = xv.data.slope_estimates(PANEL, "income", "growth")
    colours = {t.marker.color: len(t.x) for t in fig.data}
    assert sum(colours.values()) == data.slope.size
    assert (len(colours) == 2) == (0 < data.n_differ < data.n_estimated)


def test_the_common_slope_is_marked_and_the_first_unit_is_on_top() -> None:
    fig = xv.interactive.slope_estimates(PANEL, "income", "growth")
    data = xv.data.slope_estimates(PANEL, "income", "growth")
    assert [s.x0 for s in fig.layout.shapes] == [pytest.approx(data.common)]
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]


def test_the_highlighted_units_are_in_bold_on_the_axis() -> None:
    fig = xv.interactive.slope_estimates(PANEL, "income", "growth", highlight=["C03"])
    bold = [t for t in fig.layout.yaxis.ticktext if t.startswith("<b>")]
    assert bold == ["<b>C03</b>"]
