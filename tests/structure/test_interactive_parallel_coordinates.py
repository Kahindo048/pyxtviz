"""The interactive figure ``parallel_coordinates``: what is drawn (plan M.2.2)."""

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


def test_the_units_are_lines_across_the_standardised_variables() -> None:
    fig = xv.interactive.parallel_coordinates(PANEL, VARIABLES, highlight=["C03"])
    data = xv.data.parallel_coordinates(PANEL, VARIABLES, highlight=["C03"])
    grey = fig.data[0]
    assert grey.mode == "lines" and grey.line.color == get_theme("paper").grey
    assert [x for x in grey.x if x is not None][:4] == VARIABLES
    assert grey.x.count(None) == data.selection.n_shown - 1  # every unit but the highlighted one
    assert fig.layout.xaxis.type == "category"


def test_the_highlighted_unit_is_a_named_coloured_line_with_its_label() -> None:
    fig = xv.interactive.parallel_coordinates(PANEL, VARIABLES, highlight=["C03", "C17"])
    data = xv.data.parallel_coordinates(PANEL, VARIABLES, highlight=["C03", "C17"])
    named = [t for t in fig.data if t.name]
    assert [t.name for t in named] == ["C03", "C17"]
    row = [str(u) for u in data.labels].index("C03")
    np.testing.assert_allclose(named[0].y, data.z[row])
    assert named[0].line.color != named[1].line.color
    assert {a.text for a in fig.layout.annotations} >= {"C03", "C17"}


def test_each_variable_has_its_vertical_axis_and_zero_is_marked() -> None:
    fig = xv.interactive.parallel_coordinates(PANEL, VARIABLES)
    verticals = [s for s in fig.layout.shapes if s.x0 == s.x1]
    assert [s.x0 for s in verticals] == VARIABLES
    assert any(s.y0 == 0.0 for s in fig.layout.shapes)
    assert tuple(fig.layout.xaxis.range) == (-0.3, 3.3)


def test_a_sample_is_said_in_the_note() -> None:
    fig = xv.interactive.parallel_coordinates(PANEL, VARIABLES, sample=10)
    data = xv.data.parallel_coordinates(PANEL, VARIABLES, sample=10)
    assert data.selection.n_shown == 10
    assert any(
        "10" in a.text and str(data.selection.n_total) in a.text for a in fig.layout.annotations
    )
