"""The interactive figure ``unit_radar``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "wage", "trade"]


def test_each_unit_is_a_closed_polygon_over_the_variables() -> None:
    fig = xv.interactive.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    data = xv.data.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    assert [t.name for t in fig.data] == ["C03", "C17"]
    for trace, scaled in zip(fig.data, data.scaled, strict=True):
        assert trace.fill == "toself" and list(trace.theta) == [*VARIABLES, VARIABLES[0]]
        np.testing.assert_allclose(trace.r[:-1], np.nan_to_num(scaled))
        assert trace.r[0] == trace.r[-1]


def test_the_hover_gives_the_mean_in_the_unit_of_the_variable() -> None:
    fig = xv.interactive.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    data = xv.data.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    raw = data.low + data.scaled[0] * (data.high - data.low)
    np.testing.assert_allclose(fig.data[0].customdata[:-1], raw)
    np.testing.assert_allclose(raw, data.mean[0])


def test_the_scale_goes_from_0_to_1_and_the_first_variable_is_at_the_top() -> None:
    fig = xv.interactive.unit_radar(PANEL, VARIABLES, units=["C03"])
    polar = fig.layout.polar
    assert tuple(polar.radialaxis.range) == (0, 1)
    assert polar.angularaxis.direction == "clockwise" and polar.angularaxis.rotation == 90


def test_the_key_can_be_removed() -> None:
    shown = xv.interactive.unit_radar(PANEL, VARIABLES, units=["C03", "C17"])
    hidden = xv.interactive.unit_radar(PANEL, VARIABLES, units=["C03", "C17"], legend=False)
    assert shown.layout.showlegend is not False and hidden.layout.showlegend is False
