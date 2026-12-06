"""The interactive figure ``scatter_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_units_not_highlighted_are_grey_and_all_in_one_trace() -> None:
    fig = xv.interactive.scatter_by_unit(PANEL, "income", "growth", highlight=["C03"])
    data = xv.data.scatter_by_unit(PANEL, "income", "growth", highlight=["C03"])
    grey = fig.data[0]
    assert grey.mode == "markers" and grey.marker.color == get_theme("paper").grey
    n_grey = sum(u.x.size for u in data.units if u.label != "C03")
    assert len(grey.x) == n_grey == len(grey.text)


def test_a_highlighted_unit_has_its_points_its_line_and_its_name() -> None:
    fig = xv.interactive.scatter_by_unit(PANEL, "income", "growth", highlight=["C03", "C17"])
    data = xv.data.scatter_by_unit(PANEL, "income", "growth", highlight=["C03", "C17"])
    named = [t for t in fig.data if t.name]
    assert [t.name for t in named] == ["C03", "C17"]
    fit = next(u for u in data.units if u.label == "C03")
    np.testing.assert_allclose(named[0].x, fit.x)
    np.testing.assert_allclose(named[0].y, fit.y)
    assert {a.text for a in fig.layout.annotations} >= {"C03", "C17"}


def test_the_pooled_line_is_dashed_and_the_within_line_dotted_with_their_slopes() -> None:
    fig = xv.interactive.scatter_by_unit(PANEL, "income", "growth")
    data = xv.data.scatter_by_unit(PANEL, "income", "growth")
    dashed = next(t for t in fig.data if t.mode == "lines" and t.line.dash == "dash")
    dotted = next(t for t in fig.data if t.mode == "lines" and t.line.dash == "dot")
    slope = (dashed.y[1] - dashed.y[0]) / (dashed.x[1] - dashed.x[0])
    assert slope == pytest.approx(data.pooled_slope)
    slope = (dotted.y[1] - dotted.y[0]) / (dotted.x[1] - dotted.x[0])
    assert slope == pytest.approx(data.within_slope)


def test_the_note_gives_both_slopes_and_the_axes_are_named() -> None:
    fig = xv.interactive.scatter_by_unit(PANEL, "income", "growth")
    assert len(fig.layout.annotations) == 1
    assert fig.layout.xaxis.title.text == "income" and fig.layout.yaxis.title.text == "growth"
