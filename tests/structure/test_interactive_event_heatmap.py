"""The interactive figure ``event_heatmap``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_grid_is_the_values_of_the_treated_units_around_the_event() -> None:
    fig = xv.interactive.event_heatmap(PANEL, "income", indicator="reform")
    data = xv.data.event_heatmap(PANEL, "income", indicator="reform")
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.grid, equal_nan=True)
    assert list(heat.x) == [int(s) for s in data.steps]
    assert list(heat.y) == [str(u) for u in data.labels]


def test_the_event_is_marked_between_the_last_step_before_and_the_first_after() -> None:
    fig = xv.interactive.event_heatmap(PANEL, "income", indicator="reform")
    (line,) = fig.layout.shapes
    assert line.x0 == line.x1 == -0.5 and line.line.dash == "dot"


def test_rebased_values_use_a_scale_that_is_symmetric_around_zero() -> None:
    plain = xv.interactive.event_heatmap(PANEL, "income", indicator="reform")
    rebased = xv.interactive.event_heatmap(PANEL, "income", indicator="reform", rebase=True)
    assert plain.data[0].zmin is None
    assert rebased.data[0].zmin == -rebased.data[0].zmax
    assert plain.data[0].colorscale != rebased.data[0].colorscale


def test_the_first_unit_is_on_top_and_the_axis_says_how_the_units_are_ordered() -> None:
    by_event = xv.interactive.event_heatmap(PANEL, "income", indicator="reform", sort="event")
    by_mean = xv.interactive.event_heatmap(PANEL, "income", indicator="reform", sort="mean")
    assert by_event.layout.yaxis.autorange == "reversed"
    assert by_event.layout.yaxis.title.text != by_mean.layout.yaxis.title.text
