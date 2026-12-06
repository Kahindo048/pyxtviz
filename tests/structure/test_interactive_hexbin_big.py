"""The interactive figure ``hexbin_big``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_hexagon_per_occupied_cell() -> None:
    fig = xv.interactive.hexbin_big(PANEL, "income", "growth")
    data = xv.data.hexbin_big(PANEL, "income", "growth")
    hexagons = [s for s in fig.layout.shapes if s.type == "path"]
    assert len(hexagons) == data.count.size
    assert all(s.path.startswith("M") and s.path.endswith("Z") for s in hexagons)


def test_the_pointer_gives_the_count_of_the_cell() -> None:
    fig = xv.interactive.hexbin_big(PANEL, "income", "growth")
    data = xv.data.hexbin_big(PANEL, "income", "growth")
    (cells,) = fig.data
    np.testing.assert_allclose(cells.x, data.centre_x)
    np.testing.assert_allclose(cells.y, data.centre_y)
    np.testing.assert_array_equal(cells.customdata, data.count)
    assert "observations" in cells.hovertemplate and cells.marker.opacity == 0


def test_the_colour_bar_names_the_count_and_the_note_gives_the_correlation() -> None:
    fig = xv.interactive.hexbin_big(PANEL, "income", "growth")
    data = xv.data.hexbin_big(PANEL, "income", "growth")
    assert fig.data[0].marker.showscale is True
    assert fig.data[0].marker.colorbar.title.text
    assert any(str(data.n_obs) in a.text for a in fig.layout.annotations)
    assert fig.layout.xaxis.title.text == "income" and fig.layout.yaxis.title.text == "growth"


def test_a_larger_grid_gives_more_cells() -> None:
    coarse = xv.interactive.hexbin_big(PANEL, "income", "growth", gridsize=8)
    fine = xv.interactive.hexbin_big(PANEL, "income", "growth", gridsize=24)
    assert len(fine.layout.shapes) > len(coarse.layout.shapes)
