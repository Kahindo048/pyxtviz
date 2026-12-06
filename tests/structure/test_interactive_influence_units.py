"""The interactive figure ``influence_units``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_point_is_the_statistic_without_one_unit() -> None:
    fig = xv.interactive.influence_units(PANEL, "growth", top=5)
    data = xv.data.influence_units(PANEL, "growth")
    points = fig.data[1]
    assert len(points.x) == 5
    assert set(np.round(points.x, 8)) <= set(np.round(data.without, 8))
    assert list(points.x) == sorted(points.x)
    assert set(points.text) <= {str(u) for u in data.labels}


def test_the_most_influential_units_are_the_ones_shown() -> None:
    fig = xv.interactive.influence_units(PANEL, "growth", top=3)
    data = xv.data.influence_units(PANEL, "growth")
    biggest = {str(data.labels[i]) for i in np.argsort(-np.abs(data.shift))[:3]}
    assert set(fig.data[1].text) == biggest


def test_the_statistic_with_all_the_units_is_the_vertical_line() -> None:
    fig = xv.interactive.influence_units(PANEL, "growth")
    data = xv.data.influence_units(PANEL, "growth")
    assert [s.x0 for s in fig.layout.shapes] == [pytest.approx(data.full)]
    assert [a.text for a in fig.layout.annotations] == [f"all units: {data.full:.4f}"]
    assert "<br>" in fig.layout.title.text


def test_a_number_of_units_that_is_not_a_positive_integer_is_refused() -> None:
    for bad in (0, -2, 1.5, True):
        with pytest.raises(VizError):
            xv.interactive.influence_units(PANEL, "growth", top=bad)
