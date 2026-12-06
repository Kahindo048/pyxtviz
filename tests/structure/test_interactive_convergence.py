"""The interactive figure ``convergence``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_cloud_is_the_initial_level_against_the_growth_of_the_computation() -> None:
    fig = xv.interactive.convergence(PANEL, "output")
    data = xv.data.convergence(PANEL, "output")
    cloud = fig.data[0]
    np.testing.assert_allclose(cloud.x, data.initial)
    np.testing.assert_allclose(cloud.y, data.growth)


def test_the_line_is_the_regression_and_the_note_gives_the_coefficient() -> None:
    fig = xv.interactive.convergence(PANEL, "output")
    data = xv.data.convergence(PANEL, "output")
    line = fig.data[1]
    ends = np.array([np.min(data.initial), np.max(data.initial)])
    np.testing.assert_allclose(line.y, data.intercept + data.beta * ends)
    assert any(
        f"{data.beta:.3g}" in a.text or f"{data.beta:.2f}" in a.text for a in fig.layout.annotations
    )


def test_the_title_gives_the_verdict() -> None:
    fig = xv.interactive.convergence(PANEL, "output")
    data = xv.data.convergence(PANEL, "output")
    assert ("convergence" if data.converges else "divergence") in fig.layout.title.text


def test_the_zero_growth_line_is_drawn_under_the_cloud() -> None:
    fig = xv.interactive.convergence(PANEL, "output")
    (zero,) = fig.layout.shapes
    assert zero.y0 == zero.y1 == 0.0 and zero.layer == "below"
