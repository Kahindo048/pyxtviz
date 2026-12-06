"""The interactive figure ``balance_cost``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_thresholds_and_the_windows_are_the_shares_of_the_computation() -> None:
    fig = xv.interactive.balance_cost(PANEL)
    data = xv.data.balance_cost(PANEL)
    units, obs, window_units, window_obs, block = fig.data
    np.testing.assert_allclose(units.y, data.units_share)
    np.testing.assert_allclose(obs.y, data.obs_share)
    np.testing.assert_array_equal(units.x, data.k)
    np.testing.assert_allclose(window_units.y, data.window_units_share)
    np.testing.assert_allclose(window_obs.y, data.window_obs_share)
    np.testing.assert_array_equal(window_obs.x, data.lengths)
    assert units.line.shape == "hv" and window_units.line.shape is None


def test_the_largest_balanced_block_is_marked_and_written() -> None:
    fig = xv.interactive.balance_cost(PANEL)
    data = xv.data.balance_cost(PANEL)
    block = fig.data[-1]
    assert (block.x[0], block.y[0]) == (data.block_periods, data.block_share)
    assert any(
        str(data.block_units) in a.text and str(data.block_periods) in a.text
        for a in fig.layout.annotations
    )


def test_both_panels_are_on_the_same_scale_of_shares_and_the_curves_are_named() -> None:
    fig = xv.interactive.balance_cost(PANEL)
    assert tuple(fig.layout.yaxis.range) == (0, 1.03) and fig.layout.yaxis2.matches == "y"
    texts = {a.text for a in fig.layout.annotations}
    assert {"units", "observations", "Keep units with T_i >= k"} <= texts
    assert fig.layout.xaxis.title.text == "Minimum observations per unit, k"
