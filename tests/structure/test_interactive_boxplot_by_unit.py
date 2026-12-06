"""The interactive figure ``boxplot_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_has_a_box_with_the_statistics_of_the_computation() -> None:
    fig = xv.interactive.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    data = xv.data.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    boxes = [t for t in fig.data if t.type == "box"]
    assert [t.name for t in boxes] == [str(u) for u in data.labels]
    for i, box in enumerate(boxes):
        assert box.q1[0] == data.q1[i] and box.median[0] == data.median[i]
        assert box.q3[0] == data.q3[i]
        assert (
            box.lowerfence[0] == data.whisker_low[i] and box.upperfence[0] == data.whisker_high[i]
        )
        assert box.orientation == "h"


def test_the_outside_values_are_points_on_the_row_of_their_unit() -> None:
    fig = xv.interactive.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    data = xv.data.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    points = fig.data[-1]
    assert points.type == "scatter" and len(points.x) == data.outlier_row.size
    assert list(points.y) == [str(data.labels[int(r)]) for r in data.outlier_row]


def test_the_highest_median_is_on_top_and_the_pooled_median_is_marked_and_named() -> None:
    fig = xv.interactive.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    data = xv.data.boxplot_by_unit(PANEL, "growth", sample=8, seed=2)
    assert fig.layout.yaxis.autorange == "reversed"
    assert list(fig.layout.yaxis.categoryarray) == [str(u) for u in data.labels]
    (line,) = fig.layout.shapes
    assert line.x0 == line.x1 == float(data.pooled_median) and line.line.dash == "dot"
    assert "median of all observations" in [a.text for a in fig.layout.annotations]


def test_a_highlighted_unit_is_in_colour_and_the_sample_is_announced() -> None:
    fig = xv.interactive.boxplot_by_unit(PANEL, "growth", sample=8, seed=2, highlight=["C03"])
    colours = {t.name: t.line.color for t in fig.data if t.type == "box"}
    assert colours["C03"] != get_theme("paper").colors[0]
    assert len({c for n, c in colours.items() if n != "C03"}) == 1
    assert any("of 30 units (seed 2)" in a.text for a in fig.layout.annotations)
