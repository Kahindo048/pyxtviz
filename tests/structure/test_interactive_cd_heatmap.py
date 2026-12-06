"""The interactive figure ``cd_heatmap``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_map_is_the_correlation_between_the_units() -> None:
    fig = xv.interactive.cd_heatmap(PANEL, "income")
    data = xv.data.cd_heatmap(PANEL, "income")
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.corr, equal_nan=True)
    assert (heat.zmin, heat.zmax) == (-1.0, 1.0)
    assert list(heat.x) == list(heat.y) == [str(u) for u in data.labels]


def test_the_scale_is_diverging_and_the_cells_that_are_not_defined_are_grey() -> None:
    paper = get_theme("paper")
    fig = xv.interactive.cd_heatmap(PANEL, "income")
    assert fig.layout.plot_bgcolor == paper.grid
    assert fig.data[0].colorscale[0][1] != fig.data[0].colorscale[-1][1]


def test_the_highlighted_units_are_in_bold_and_colour_on_both_axes() -> None:
    fig = xv.interactive.cd_heatmap(PANEL, "income", highlight=["C03", "C17"])
    for ticks in (fig.layout.xaxis.ticktext, fig.layout.yaxis.ticktext):
        assert len(ticks) == 30 and sum("<b>" in t for t in ticks) == 2


def test_the_title_gives_the_average_correlation_and_the_cd_test() -> None:
    fig = xv.interactive.cd_heatmap(PANEL, "income")
    data = xv.data.cd_heatmap(PANEL, "income")
    assert f"{data.dependence.average:.2f}" in fig.layout.title.text
    assert f"CD = {data.dependence.cd:.2f}" in fig.layout.title.text


def test_sorting_the_units_by_correlation_changes_the_axis_title() -> None:
    by_unit = xv.interactive.cd_heatmap(PANEL, "income", sort="unit")
    by_corr = xv.interactive.cd_heatmap(PANEL, "income", sort="correlation")
    assert by_unit.layout.yaxis.title.text != by_corr.layout.yaxis.title.text
