"""The interactive figure ``acf_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_overall_autocorrelation_of_the_computation() -> None:
    fig = xv.interactive.acf_by_unit(PANEL, "output", max_lag=5)
    data = xv.data.acf_by_unit(PANEL, "output", max_lag=5)
    bars = next(t for t in fig.data if t.type == "bar")
    np.testing.assert_allclose(bars.x, data.lags)
    np.testing.assert_allclose(bars.y, np.nan_to_num(data.overall))


def test_the_band_is_plus_and_minus_the_significance_bound() -> None:
    fig = xv.interactive.acf_by_unit(PANEL, "output", max_lag=5)
    data = xv.data.acf_by_unit(PANEL, "output", max_lag=5)
    upper, lower = fig.data[0], fig.data[1]
    np.testing.assert_allclose(upper.y, data.band)
    np.testing.assert_allclose(lower.y, -data.band)
    assert lower.fill == "tonexty"


def test_the_units_not_in_colour_are_one_grey_trace_and_a_highlighted_one_is_named() -> None:
    fig = xv.interactive.acf_by_unit(PANEL, "output", max_lag=5, sample=8, highlight=["C03"])
    grey = next(t for t in fig.data if t.type == "scatter" and t.opacity == 0.5)
    assert "%{text}" in grey.hovertemplate
    assert "C03" in [t.name for t in fig.data] and "C03" in {a.text for a in fig.layout.annotations}


def test_the_axes_are_those_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.acf_by_unit(PANEL, "output", max_lag=5)
    assert fig.layout.xaxis.title.text == "Lag (periods)"
    assert fig.layout.yaxis.title.text == "Autocorrelation"
    assert tuple(fig.layout.yaxis.range) == (-1.05, 1.05)
    assert list(fig.layout.xaxis.tickvals) == [1.0, 2.0, 3.0, 4.0, 5.0]
