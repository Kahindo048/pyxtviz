"""The interactive figure ``period_summary``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_median_and_the_mean_are_those_of_the_computation() -> None:
    fig = xv.interactive.period_summary(PANEL, "growth")
    data = xv.data.period_summary(PANEL, "growth")
    median, mean = fig.data[4], fig.data[5]
    np.testing.assert_allclose(np.asarray(median.y, dtype=float), data.median, equal_nan=True)
    np.testing.assert_allclose(np.asarray(mean.y, dtype=float), data.mean, equal_nan=True)
    assert (median.name, mean.name) == ("median", "mean") and mean.line.dash == "dash"


def test_the_two_bands_are_the_quartiles_and_the_5th_95th_percentiles() -> None:
    fig = xv.interactive.period_summary(PANEL, "growth")
    data = xv.data.period_summary(PANEL, "growth")
    for upper, lower, top, bottom in (
        (fig.data[0], fig.data[1], data.p95, data.p05),
        (fig.data[2], fig.data[3], data.q3, data.q1),
    ):
        np.testing.assert_allclose(np.asarray(upper.y, dtype=float), top, equal_nan=True)
        np.testing.assert_allclose(np.asarray(lower.y, dtype=float), bottom, equal_nan=True)
        assert lower.fill == "tonexty"


def test_the_two_lines_are_named_at_their_end_and_the_axes_are_those_of_matplotlib() -> None:
    fig = xv.interactive.period_summary(PANEL, "growth")
    assert {"median", "mean"} <= {a.text for a in fig.layout.annotations}
    axes = xv.period_summary(PANEL, "growth")
    assert fig.layout.xaxis.title.text == axes.get_xlabel() == "year"
    assert fig.layout.yaxis.title.text == axes.get_ylabel() == "growth"
    assert fig.layout.title.text == "growth: centre and spread by period"
