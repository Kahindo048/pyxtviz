"""The interactive figure ``qq_between_within``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_plot_for_the_between_and_one_for_the_within_samples() -> None:
    fig = xv.interactive.qq_between_within(PANEL, "growth")
    data = xv.data.qq_between_within(PANEL, "growth")
    clouds = [t for t in fig.data if t.mode == "markers"]
    assert len(clouds) == len(data.panels) == 2
    for trace, part in zip(clouds, data.panels, strict=True):
        np.testing.assert_allclose(trace.x, part.theoretical)
        np.testing.assert_allclose(trace.y, part.sample)


def test_the_reference_line_is_y_equals_x_and_both_axes_share_their_limits() -> None:
    fig = xv.interactive.qq_between_within(PANEL, "growth")
    lines = [t for t in fig.data if t.mode == "lines"]
    assert all(list(t.x) == list(t.y) for t in lines) and len(lines) == 2
    assert tuple(fig.layout.xaxis.range) == tuple(fig.layout.yaxis.range)
    assert fig.layout.xaxis.range[0] == -fig.layout.xaxis.range[1]


def test_each_plot_says_the_count_the_moments_and_the_normality_test() -> None:
    fig = xv.interactive.qq_between_within(PANEL, "growth")
    data = xv.data.qq_between_within(PANEL, "growth")
    texts = [a.text for a in fig.layout.annotations if "Jarque-Bera" in a.text]
    assert len(texts) == 2
    assert all(f"n = {p.n}" in t for t, p in zip(texts, data.panels, strict=True))
    assert "growth" in fig.layout.title.text
