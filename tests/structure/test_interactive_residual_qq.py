"""The interactive figure ``residual_qq``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_plot_for_the_levels_and_one_for_the_differences() -> None:
    fig = xv.interactive.residual_qq(PANEL, "growth")
    data = xv.data.residual_qq(PANEL, "growth")
    clouds = [t for t in fig.data if t.mode == "markers"]
    assert len(clouds) == len(data.panels)
    for trace, part in zip(clouds, data.panels, strict=True):
        np.testing.assert_allclose(trace.x, part.theoretical)
        np.testing.assert_allclose(trace.y, part.sample)


def test_the_reference_line_and_the_shared_limits() -> None:
    fig = xv.interactive.residual_qq(PANEL, "growth")
    lines = [t for t in fig.data if t.mode == "lines"]
    assert lines and all(list(t.x) == list(t.y) for t in lines)
    assert tuple(fig.layout.xaxis.range) == tuple(fig.layout.yaxis.range)


def test_the_plots_are_titled_and_the_title_names_the_variable() -> None:
    fig = xv.interactive.residual_qq(PANEL, "growth")
    assert len([a for a in fig.layout.annotations if "Jarque-Bera" in a.text]) == 2
    assert "growth" in fig.layout.title.text
