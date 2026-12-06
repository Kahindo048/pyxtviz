"""The interactive figure ``cross_corr``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_bar_per_lag_for_the_overall_and_the_within_correlation() -> None:
    fig = xv.interactive.cross_corr(PANEL, "income", "growth", max_lag=3)
    data = xv.data.cross_corr(PANEL, "income", "growth", max_lag=3)
    bars = [t for t in fig.data if t.type == "bar"]
    assert len(bars) == 2 and fig.layout.barmode == "group"
    np.testing.assert_allclose(bars[0].x, data.lags)
    np.testing.assert_allclose(bars[0].y, np.nan_to_num(data.overall))
    np.testing.assert_allclose(bars[1].y, np.nan_to_num(data.within))
    assert bars[0].name and bars[1].name and bars[0].name != bars[1].name


def test_the_band_is_the_noise_level_around_zero_and_zero_is_marked() -> None:
    fig = xv.interactive.cross_corr(PANEL, "income", "growth", max_lag=3)
    data = xv.data.cross_corr(PANEL, "income", "growth", max_lag=3)
    edges = [t for t in fig.data if t.type == "scatter"]
    np.testing.assert_allclose(edges[0].y, data.band)  # the upper edge, then the lower one
    np.testing.assert_allclose(edges[1].y, -data.band)
    assert any(s.y0 == 0.0 for s in fig.layout.shapes)
    assert tuple(fig.layout.yaxis.range) == (-1.05, 1.05)


def test_each_lag_has_its_tick_and_the_key_is_shown() -> None:
    fig = xv.interactive.cross_corr(PANEL, "income", "growth", max_lag=3)
    data = xv.data.cross_corr(PANEL, "income", "growth", max_lag=3)
    assert list(fig.layout.xaxis.tickvals) == [float(v) for v in data.lags]
    assert fig.layout.showlegend is True
    assert "income" in fig.layout.xaxis.title.text and "growth" in fig.layout.xaxis.title.text
