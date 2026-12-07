"""The interactive figure ``test_pvalues``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_test_that_ran_is_a_point_at_its_p_value_on_a_log_scale() -> None:
    fig = xv.interactive.test_pvalues(PANEL, "growth")
    data = xv.data.test_pvalues(PANEL, "growth")
    points = [t for t in fig.data if t.text and t.text[0].startswith("p ")]
    assert len(points) == int(np.sum(data.ran))
    for trace, i in zip(points, np.flatnonzero(data.ran), strict=True):
        assert trace.x[0] == pytest.approx(max(data.pvalue[i], 1e-4))
    assert fig.layout.xaxis.type == "log"


def test_a_test_that_rejects_is_a_filled_point_and_one_that_keeps_is_hollow() -> None:
    fig = xv.interactive.test_pvalues(PANEL, "growth")
    data = xv.data.test_pvalues(PANEL, "growth")
    paper = get_theme("paper")
    points = [t for t in fig.data if t.text and t.text[0].startswith("p ")]
    for trace, i in zip(points, np.flatnonzero(data.ran), strict=True):
        filled = trace.marker.color != paper.background
        assert filled == bool(data.rejects[i])


def test_the_level_is_marked_and_the_zone_of_rejection_is_shaded() -> None:
    fig = xv.interactive.test_pvalues(PANEL, "growth", level=0.1)
    zone = next(s for s in fig.layout.shapes if s.type == "rect")
    assert zone.x1 == 0.1
    assert any(s.line.dash == "dash" and s.x0 == 0.1 for s in fig.layout.shapes)


def test_the_names_and_the_nulls_are_written_and_the_key_can_be_removed() -> None:
    fig = xv.interactive.test_pvalues(PANEL, "growth")
    data = xv.data.test_pvalues(PANEL, "growth")
    assert list(fig.layout.yaxis.ticktext) == list(data.names)
    assert fig.layout.showlegend is True
    hidden = xv.interactive.test_pvalues(PANEL, "growth", legend=False)
    assert not hidden.layout.showlegend
    assert str(data.n_run) in fig.layout.title.text
