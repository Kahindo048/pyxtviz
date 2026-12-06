"""The interactive figure ``unit_card``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_card_has_three_panels_with_titles() -> None:
    fig = xv.interactive.unit_card(PANEL, "growth", unit="C03")
    data = xv.data.unit_card(PANEL, "growth", unit="C03")
    titles = [a.text for a in fig.layout.annotations]
    assert len(titles) == 3 and f"{100 * data.percentile:.0f}" in titles[1]
    assert "C03" in fig.layout.title.text and "growth" in fig.layout.title.text


def test_the_trajectory_is_drawn_over_the_quartiles_and_the_median_of_the_units() -> None:
    fig = xv.interactive.unit_card(PANEL, "growth", unit="C03")
    data = xv.data.unit_card(PANEL, "growth", unit="C03")
    own = next(t for t in fig.data if t.name == "C03")
    np.testing.assert_allclose(own.y, data.values)
    median = next(t for t in fig.data if t.line.dash == "dash")
    np.testing.assert_allclose(median.y, data.median)
    assert len([t for t in fig.data if getattr(t, "fill", None) == "tonexty"]) == 1


def test_the_histogram_has_the_mean_of_the_unit_marked() -> None:
    fig = xv.interactive.unit_card(PANEL, "growth", unit="C03")
    data = xv.data.unit_card(PANEL, "growth", unit="C03")
    bars = [t for t in fig.data if t.type == "bar"]
    np.testing.assert_allclose(bars[0].y, data.counts)
    assert [s.x0 for s in fig.layout.shapes] == [pytest.approx(data.mean)]


def test_the_gaps_are_a_bar_per_variable_in_percent() -> None:
    fig = xv.interactive.unit_card(PANEL, "growth", unit="C03")
    data = xv.data.unit_card(PANEL, "growth", unit="C03")
    gaps = [t for t in fig.data if t.type == "bar"][-1]
    assert gaps.orientation == "h" and list(gaps.y) == list(data.missing_names)
    np.testing.assert_allclose(gaps.x, 100 * data.missing_share)
    assert tuple(fig.layout.xaxis3.range) == (0, 100)
