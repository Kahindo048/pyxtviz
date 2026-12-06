"""The interactive figure ``ridgeline_time``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_ridge_per_period_with_the_density_of_the_computation() -> None:
    fig = xv.interactive.ridgeline_time(PANEL, "growth")
    data = xv.data.ridgeline_time(PANEL, "growth")
    k = data.positions.size
    ridges = [t for t in fig.data if t.fill == "tonexty"]
    assert len(ridges) == k == 12
    assert [t.name for t in ridges] == [str(p) for p in PANEL.calendar.labels(data.positions)]
    shape = ridges[0].y - np.asarray(fig.data[0].y)
    np.testing.assert_allclose(shape / shape.max(), data.density[0] / data.density[0].max())


def test_the_earliest_period_is_on_top_and_the_ridges_are_opaque() -> None:
    fig = xv.interactive.ridgeline_time(PANEL, "growth")
    baselines = [float(fig.data[3 * i].y[0]) for i in range(12)]
    assert baselines == sorted(baselines, reverse=True) and baselines[0] == 0.0
    ridge = fig.data[1]
    assert ridge.fillcolor == get_theme("paper").colors[0]


def test_the_median_of_each_period_is_a_tick_at_the_foot_of_its_ridge() -> None:
    fig = xv.interactive.ridgeline_time(PANEL, "growth")
    data = xv.data.ridgeline_time(PANEL, "growth")
    ticks = [fig.data[3 * i + 2] for i in range(12)]
    np.testing.assert_allclose([t.x[0] for t in ticks], data.median)


def test_the_periods_name_the_rows_and_the_note_gives_the_bandwidth() -> None:
    fig = xv.interactive.ridgeline_time(PANEL, "growth")
    data = xv.data.ridgeline_time(PANEL, "growth")
    assert list(fig.layout.yaxis.ticktext) == [
        str(p) for p in PANEL.calendar.labels(data.positions)
    ]
    assert fig.layout.yaxis.title.text == "year"
    assert any(
        f"{data.bandwidth:.2g}" in a.text or f"{data.bandwidth:.3g}" in a.text
        for a in fig.layout.annotations
    )
