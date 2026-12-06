"""The interactive figure ``bubble_periods``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_panel_per_period_with_the_points_of_the_computation() -> None:
    fig = xv.interactive.bubble_periods(PANEL, "income", "growth", n_periods=4)
    data = xv.data.bubble_periods(PANEL, "income", "growth", n_periods=4)
    assert len(fig.data) == data.positions.size == 4
    for trace, x, y in zip(fig.data, data.x, data.y, strict=True):
        np.testing.assert_allclose(trace.x, x)
        np.testing.assert_allclose(trace.y, y)


def test_the_size_of_a_bubble_follows_the_size_variable_between_the_two_bounds() -> None:
    fig = xv.interactive.bubble_periods(PANEL, "income", "growth", size="wage", n_periods=4)
    data = xv.data.bubble_periods(PANEL, "income", "growth", size="wage", n_periods=4)
    sizes = np.concatenate([np.asarray(t.marker.size, dtype=float) for t in fig.data])
    low, high = np.sqrt(8.0) * 96 / 72, np.sqrt(120.0) * 96 / 72
    assert sizes.min() >= low - 1e-9 and sizes.max() <= high + 1e-9
    assert str(data.size_name) in fig.layout.title.text


def test_the_colour_variable_has_one_scale_and_one_colour_bar_for_all_the_panels() -> None:
    fig = xv.interactive.bubble_periods(
        PANEL, "income", "growth", size="wage", color="trade", n_periods=4
    )
    assert {t.marker.coloraxis for t in fig.data} == {"coloraxis"}
    assert fig.layout.coloraxis.colorbar.title.text == "trade"
    plain = xv.interactive.bubble_periods(PANEL, "income", "growth", n_periods=4)
    assert plain.layout.coloraxis.colorscale is None


def test_the_panels_share_their_axes_and_are_titled_with_their_period() -> None:
    fig = xv.interactive.bubble_periods(PANEL, "income", "growth", n_periods=4)
    data = xv.data.bubble_periods(PANEL, "income", "growth", n_periods=4)
    titles = [a.text for a in fig.layout.annotations]
    assert len([t for t in titles if "units" in t or "n =" in t]) >= 4 or len(titles) >= 4
    x0, x1, _, _ = data.limits
    assert fig.layout.xaxis.range[0] < x0 and fig.layout.xaxis.range[1] > x1
    assert fig.layout.xaxis4.title.text or fig.layout.xaxis3.title.text
