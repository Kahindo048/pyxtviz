"""The interactive figure ``group_comparison``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_left_panel_has_a_median_line_and_a_band_per_group() -> None:
    fig = xv.interactive.group_comparison(PANEL, "growth", by="region")
    data = xv.data.group_comparison(PANEL, "growth", by="region")
    lines = [t for t in fig.data if getattr(t, "mode", None) == "lines" and t.name]
    assert len(lines) == data.n_groups
    for trace, median in zip(lines, data.median, strict=True):
        np.testing.assert_allclose(trace.y, median)
    bands = [t for t in fig.data if getattr(t, "fill", None) == "tonexty"]
    assert len(bands) == data.n_groups


def test_the_right_panel_has_one_box_per_group_with_the_computed_quartiles() -> None:
    fig = xv.interactive.group_comparison(PANEL, "growth", by="region")
    data = xv.data.group_comparison(PANEL, "growth", by="region")
    boxes = [t for t in fig.data if t.type == "box"]
    assert len(boxes) == data.n_groups
    np.testing.assert_allclose([b.q1[0] for b in boxes], data.box_q1)
    np.testing.assert_allclose([b.median[0] for b in boxes], data.box_median)
    np.testing.assert_allclose([b.q3[0] for b in boxes], data.box_q3)


def test_the_panels_share_their_scale_and_are_titled() -> None:
    fig = xv.interactive.group_comparison(PANEL, "growth", by="region")
    assert fig.layout.yaxis2.matches == "y"
    titles = [a.text for a in fig.layout.annotations]
    assert len([t for t in titles if t]) >= 2
    assert "growth" in fig.layout.title.text and "region" in fig.layout.title.text


def test_the_groups_are_named_at_the_end_of_their_line() -> None:
    fig = xv.interactive.group_comparison(PANEL, "growth", by="region")
    data = xv.data.group_comparison(PANEL, "growth", by="region")
    ends = {a.text for a in fig.layout.annotations}
    assert {str(name) for name in data.labels if name is not None} <= ends
