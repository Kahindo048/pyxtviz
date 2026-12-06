"""The interactive figure ``lorenz_periods``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_curve_is_the_cumulative_share_of_the_computation_named_with_its_gini() -> None:
    fig = xv.interactive.lorenz_periods(PANEL, "output")
    data = xv.data.lorenz_periods(PANEL, "output")
    curves = fig.data[1:]
    assert len(curves) == data.positions.size
    for trace, population, share, gini in zip(
        curves, data.population, data.share, data.gini, strict=True
    ):
        np.testing.assert_allclose(trace.x, population)
        np.testing.assert_allclose(trace.y, share)
        assert f"{gini:.2f}" in trace.name or f"{gini:.3f}" in trace.name


def test_the_diagonal_of_equality_is_drawn_and_the_square_is_kept() -> None:
    fig = xv.interactive.lorenz_periods(PANEL, "output")
    assert list(fig.data[0].x) == [0, 1] and list(fig.data[0].y) == [0, 1]
    assert fig.layout.yaxis.scaleanchor == "x" and fig.layout.yaxis.scaleratio == 1
    assert tuple(fig.layout.xaxis.range) == tuple(fig.layout.yaxis.range) == (0, 1)


def test_the_curves_are_named_in_the_empty_corner_in_their_colour() -> None:
    fig = xv.interactive.lorenz_periods(PANEL, "output")
    curves = fig.data[1:]
    named = [a for a in fig.layout.annotations if a.text in {t.name for t in curves}]
    assert len(named) == len(curves)
    assert {a.font.color for a in named} == {t.line.color for t in curves}


def test_the_axes_and_the_title_are_those_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.lorenz_periods(PANEL, "output")
    axes = xv.lorenz_periods(PANEL, "output")
    assert fig.layout.xaxis.title.text == axes.get_xlabel()
    assert fig.layout.yaxis.title.text == axes.get_ylabel() == "Share of the total"
