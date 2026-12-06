"""The interactive figure ``cohort_means``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_line_per_cohort_with_its_mean() -> None:
    fig = xv.interactive.cohort_means(PANEL, "growth", indicator="reform")
    data = xv.data.cohort_means(PANEL, "growth", indicator="reform")
    lines = [t for t in fig.data if t.mode == "lines"]
    assert len(lines) == data.mean.shape[0] + int(data.has_controls)
    for trace, mean in zip(lines, data.mean, strict=True):
        np.testing.assert_allclose(trace.y, mean)


def test_the_units_never_treated_are_a_thick_grey_line_and_the_others_a_dashed_one() -> None:
    fig = xv.interactive.cohort_means(PANEL, "growth", indicator="reform")
    data = xv.data.cohort_means(PANEL, "growth", indicator="reform")
    if data.has_controls:
        control = [t for t in fig.data if t.mode == "lines"][-1]
        np.testing.assert_allclose(control.y, data.control_mean)
        assert control.line.color == get_theme("paper").grey
    dashed = [t for t in fig.data if t.mode == "lines" and t.line.dash == "dash"]
    assert len(dashed) == int(np.sum(data.cohort_event < 0))


def test_the_event_of_each_cohort_is_a_triangle_on_its_line() -> None:
    fig = xv.interactive.cohort_means(PANEL, "growth", indicator="reform")
    data = xv.data.cohort_means(PANEL, "growth", indicator="reform")
    triangles = [t for t in fig.data if t.mode == "markers"]
    assert triangles and all(t.marker.symbol == "triangle-up" for t in triangles)
    assert len(triangles) <= int(np.sum(data.cohort_event >= 0))


def test_the_lines_are_named_at_their_end_and_the_axes_are_named() -> None:
    fig = xv.interactive.cohort_means(PANEL, "growth", indicator="reform")
    data = xv.data.cohort_means(PANEL, "growth", indicator="reform")
    assert len(fig.layout.annotations) >= data.mean.shape[0] + int(data.has_controls)
    assert fig.layout.xaxis.title.text == "year" and fig.layout.yaxis.title.text == "growth"
