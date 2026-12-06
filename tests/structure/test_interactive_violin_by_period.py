"""The interactive figure ``violin_by_period``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_violins_are_closed_shapes_around_each_period() -> None:
    fig = xv.interactive.violin_by_period(PANEL, "growth")
    shapes = fig.data[0]
    assert shapes.fill == "toself"
    assert shapes.x.count(None) == 12  # one closed outline per period


def test_each_violin_is_symmetric_and_no_wider_than_half_a_period() -> None:
    fig = xv.interactive.violin_by_period(PANEL, "growth")
    xs = np.array([np.nan if v is None else v for v in fig.data[0].x], dtype=float)
    periods = np.arange(2000, 2012)
    for year in periods:
        piece = xs[np.abs(xs - year) <= 0.5]
        piece = piece[~np.isnan(piece)]
        assert piece.min() >= year - 0.46 - 1e-9 and piece.max() <= year + 0.46 + 1e-9
        assert (piece.min() + piece.max()) / 2 == pytest.approx(year)


def test_the_quartile_bars_and_the_medians_are_those_of_the_computation() -> None:
    fig = xv.interactive.violin_by_period(PANEL, "growth")
    data = xv.data.violin_by_period(PANEL, "growth")
    bars = np.array([np.nan if v is None else v for v in fig.data[1].y], dtype=float)
    np.testing.assert_allclose(bars[0::3], data.q1)
    np.testing.assert_allclose(bars[1::3], data.q3)
    np.testing.assert_allclose(fig.data[2].y, data.median)
    assert fig.data[2].marker.line.color == get_theme("paper").ink


def test_the_pointer_gives_the_median_the_quartiles_and_the_number_of_observations() -> None:
    fig = xv.interactive.violin_by_period(PANEL, "growth")
    data = xv.data.violin_by_period(PANEL, "growth")
    np.testing.assert_allclose(np.asarray(fig.data[2].customdata)[:, 2], data.n_obs)
    assert "observations" in fig.data[2].hovertemplate
