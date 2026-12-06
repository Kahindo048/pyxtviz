"""The interactive figure ``lag_scatter``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_cloud_for_the_overall_and_one_for_the_within_pairs() -> None:
    fig = xv.interactive.lag_scatter(PANEL, "growth")
    data = xv.data.lag_scatter(PANEL, "growth")
    clouds = [t for t in fig.data if t.mode == "markers"]
    assert len(clouds) == 2
    np.testing.assert_allclose(clouds[0].x, data.overall.x)
    np.testing.assert_allclose(clouds[0].y, data.overall.y)
    np.testing.assert_allclose(clouds[1].x, data.within.x)
    np.testing.assert_allclose(clouds[1].y, data.within.y)


def test_the_overall_panel_has_the_45_degree_line_and_both_have_their_fit() -> None:
    fig = xv.interactive.lag_scatter(PANEL, "growth")
    lines = [t for t in fig.data if t.mode == "lines"]
    assert len(lines) == 3
    assert list(lines[0].x) == list(lines[0].y)  # the 45-degree line
    assert lines[1].line.dash == lines[2].line.dash == "dash"


def test_each_panel_says_its_slope_correlation_and_number_of_pairs() -> None:
    fig = xv.interactive.lag_scatter(PANEL, "growth", lag=2)
    data = xv.data.lag_scatter(PANEL, "growth", lag=2)
    fits = [a.text for a in fig.layout.annotations if "pairs" in a.text]
    assert len(fits) == 2 and all(str(data.n_pairs) in t for t in fits)
    assert fig.layout.xaxis.title.text == "L2.growth"
    assert fig.layout.yaxis.title.text == "growth"


def test_a_lag_that_is_not_allowed_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.lag_scatter(PANEL, "growth", lag=0)
