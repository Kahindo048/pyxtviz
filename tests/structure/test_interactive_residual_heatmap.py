"""The interactive figure ``residual_heatmap``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_grid_is_the_residual_of_each_unit_in_each_period() -> None:
    fig = xv.interactive.residual_heatmap(PANEL, "growth")
    data = xv.data.residual_heatmap(PANEL, "growth")
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.grid, equal_nan=True)
    assert list(heat.y) == [str(u) for u in data.labels]
    assert heat.zmin == -heat.zmax and heat.zmax >= data.threshold


def test_the_scale_is_diverging_and_the_first_unit_is_on_top() -> None:
    fig = xv.interactive.residual_heatmap(PANEL, "growth")
    assert fig.data[0].colorscale[0][1] != fig.data[0].colorscale[-1][1]
    assert fig.layout.yaxis.autorange == "reversed"
    assert fig.layout.plot_bgcolor == get_theme("paper").grid


def test_the_note_counts_the_large_residuals() -> None:
    fig = xv.interactive.residual_heatmap(PANEL, "growth")
    data = xv.data.residual_heatmap(PANEL, "growth")
    assert any(str(data.n_cells) in a.text for a in fig.layout.annotations)


def test_sorting_by_size_changes_the_axis_title() -> None:
    by_unit = xv.interactive.residual_heatmap(PANEL, "growth", sort="unit")
    by_size = xv.interactive.residual_heatmap(PANEL, "growth", sort="size")
    assert by_unit.layout.yaxis.title.text != by_size.layout.yaxis.title.text
