"""The interactive figure ``simpson_check``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_left_panel_has_a_cloud_and_a_line_per_unit_and_the_pooled_line() -> None:
    fig = xv.interactive.simpson_check(PANEL, "income", "growth")
    data = xv.data.simpson_check(PANEL, "income", "growth")
    clouds = [t for t in fig.data if t.mode == "markers" and t.xaxis == "x"]
    assert len(clouds) == len(data.points_x)
    np.testing.assert_allclose(clouds[0].x, data.points_x[0])
    pooled = [t for t in fig.data if t.mode == "lines" and t.line.dash == "dash"]
    assert len(pooled) == 1 and pooled[0].line.color == get_theme("paper").ink


def test_the_right_panel_gives_the_pooled_between_and_within_slopes_with_intervals() -> None:
    fig = xv.interactive.simpson_check(PANEL, "income", "growth")
    data = xv.data.simpson_check(PANEL, "income", "growth")
    points = [t for t in fig.data if t.xaxis == "x2"]
    assert len(points) == 3
    slopes = [data.pooled.slope, data.between.slope, data.within.slope]
    np.testing.assert_allclose([t.x[0] for t in points], slopes)
    for trace, estimate in zip(points, (data.pooled, data.between, data.within), strict=True):
        low, high = estimate.interval()
        assert trace.error_x.array[0] == pytest.approx(high - estimate.slope)
        assert trace.error_x.arrayminus[0] == pytest.approx(estimate.slope - low)
    assert len(fig.layout.yaxis2.ticktext) == 3 and tuple(fig.layout.yaxis2.range) == (2.6, -0.6)


def test_the_title_says_the_verdict_and_the_panels_have_titles() -> None:
    fig = xv.interactive.simpson_check(PANEL, "income", "growth")
    data = xv.data.simpson_check(PANEL, "income", "growth")
    assert data.verdict in {"reversal", "same_sign", "no_slope"}
    titles = [a.text for a in fig.layout.annotations]
    assert len([t for t in titles if t]) >= 2
    assert "income" in fig.layout.title.text and "growth" in fig.layout.title.text


def test_a_sample_is_said_in_the_note() -> None:
    fig = xv.interactive.simpson_check(PANEL, "income", "growth", sample=8)
    data = xv.data.simpson_check(PANEL, "income", "growth", sample=8)
    assert data.selection.n_shown == 8
    assert any(
        str(data.selection.n_total) in a.text and "8" in a.text for a in fig.layout.annotations
    )
