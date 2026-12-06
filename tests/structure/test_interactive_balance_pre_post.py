"""The interactive figure ``balance_pre_post``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "wage", "trade"]


def test_each_variable_has_a_point_before_and_a_hollow_point_after() -> None:
    fig = xv.interactive.balance_pre_post(PANEL, VARIABLES, indicator="reform")
    data = xv.data.balance_pre_post(PANEL, VARIABLES, indicator="reform")
    before, after = [t for t in fig.data if t.mode == "markers"]
    np.testing.assert_allclose(before.x, data.smd[0])
    np.testing.assert_allclose(after.x, data.smd[1])
    assert list(before.text) == list(data.names)
    assert after.marker.color == get_theme("paper").background


def test_the_balanced_zone_is_shaded_and_zero_is_marked() -> None:
    fig = xv.interactive.balance_pre_post(PANEL, VARIABLES, indicator="reform", threshold=0.2)
    zone = next(s for s in fig.layout.shapes if s.type == "rect")
    assert (zone.x0, zone.x1) == (-0.2, 0.2)
    assert any(s.type == "line" and s.x0 == 0 for s in fig.layout.shapes)


def test_the_first_variable_is_on_top_and_the_first_row_says_before_and_after() -> None:
    fig = xv.interactive.balance_pre_post(PANEL, VARIABLES, indicator="reform")
    data = xv.data.balance_pre_post(PANEL, VARIABLES, indicator="reform")
    assert list(fig.layout.yaxis.ticktext) == list(data.names)
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]
    assert len([a for a in fig.layout.annotations if a.yshift == 8]) == 2


def test_the_note_gives_the_threshold_and_the_number_of_cohorts() -> None:
    fig = xv.interactive.balance_pre_post(PANEL, VARIABLES, indicator="reform", threshold=0.2)
    data = xv.data.balance_pre_post(PANEL, VARIABLES, indicator="reform", threshold=0.2)
    note = next(a.text for a in fig.layout.annotations if a.yshift != 8)
    assert "0.2" in note and str(data.n_cohorts) in note
