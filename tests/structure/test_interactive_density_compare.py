"""The interactive figure ``density_compare``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_density_per_group_as_a_filled_curve_of_the_computation() -> None:
    fig = xv.interactive.density_compare(PANEL, "growth", by="region")
    data = xv.data.density_compare(PANEL, "growth", by="region")
    assert [t.name for t in fig.data] == list(data.labels)
    for trace, density in zip(fig.data, data.density, strict=True):
        np.testing.assert_allclose(trace.x, data.grid)
        np.testing.assert_allclose(trace.y, density)
        assert trace.fill == "tozeroy"


def test_each_median_is_a_dotted_line_in_the_colour_of_its_group() -> None:
    fig = xv.interactive.density_compare(PANEL, "growth", by="region")
    data = xv.data.density_compare(PANEL, "growth", by="region")
    assert sorted(s.x0 for s in fig.layout.shapes) == sorted(float(m) for m in data.median)
    assert {s.line.color for s in fig.layout.shapes} == {t.line.color for t in fig.data}
    assert {s.line.dash for s in fig.layout.shapes} == {"dot"}


def test_the_groups_are_named_in_a_legend_and_the_axis_covers_the_grid() -> None:
    fig = xv.interactive.density_compare(PANEL, "growth", by="region")
    data = xv.data.density_compare(PANEL, "growth", by="region")
    assert fig.layout.showlegend is True and all(t.showlegend for t in fig.data)
    assert tuple(fig.layout.xaxis.range) == (float(data.grid[0]), float(data.grid[-1]))
    assert fig.layout.yaxis.rangemode == "tozero"


def test_the_note_gives_the_overlap_of_two_groups_and_the_title_names_the_variable() -> None:
    two = xv.interactive.density_compare(PANEL, "growth", by="reform")
    data = xv.data.density_compare(PANEL, "growth", by="reform")
    assert data.overlap is not None
    assert any(f"{100 * data.overlap:.0f}" in a.text for a in two.layout.annotations)
    assert two.layout.title.text.startswith("growth")


def test_a_variable_that_is_not_in_the_panel_is_refused() -> None:
    with pytest.raises(Exception, match="not found"):
        xv.interactive.density_compare(PANEL, "growth", by="nothing")
