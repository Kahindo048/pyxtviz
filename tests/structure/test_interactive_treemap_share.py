"""The interactive figure ``treemap_share``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_rectangle_per_unit_and_they_fill_the_square() -> None:
    fig = xv.interactive.treemap_share(PANEL, "output")
    data = xv.data.treemap_share(PANEL, "output")
    tiles = [t for t in fig.data if t.fill == "toself"]
    assert len(tiles) == len(data.rectangles)
    area = sum(w * h for _, _, w, h in data.rectangles)
    assert area == pytest.approx(1.0)
    for tile, (x, y, w, h) in zip(tiles, data.rectangles, strict=True):
        assert (min(tile.x), max(tile.x)) == pytest.approx((x, x + w))
        assert (min(tile.y), max(tile.y)) == pytest.approx((y, y + h))


def test_the_pointer_over_a_rectangle_gives_the_unit_and_its_share() -> None:
    fig = xv.interactive.treemap_share(PANEL, "output")
    data = xv.data.treemap_share(PANEL, "output")
    tile = next(t for t in fig.data if t.fill == "toself")
    assert tile.hoveron == "fills" and tile.hoverinfo == "text"
    assert f"{100 * data.share[0]:.1f} %" in tile.hovertext


def test_the_big_rectangles_are_named_and_the_tiny_ones_are_not() -> None:
    fig = xv.interactive.treemap_share(PANEL, "output")
    data = xv.data.treemap_share(PANEL, "output")
    expected = int(np.sum(data.share >= 0.012))
    assert len(fig.layout.annotations) == expected + 1  # and the note


def test_the_groups_have_a_colour_and_a_key_with_their_share() -> None:
    fig = xv.interactive.treemap_share(PANEL, "output", by="region")
    data = xv.data.treemap_share(PANEL, "output", by="region")
    keys = [t for t in fig.data if t.mode == "markers"]
    assert len(keys) == len(data.group_labels) and fig.layout.showlegend is True
    assert all("%" in t.name for t in keys)
    plain = xv.interactive.treemap_share(PANEL, "output")
    assert not [t for t in plain.data if t.mode == "markers"]


def test_the_axes_are_hidden_and_the_note_says_the_period_and_total() -> None:
    fig = xv.interactive.treemap_share(PANEL, "output")
    assert fig.layout.xaxis.visible is False and fig.layout.yaxis.visible is False
    assert tuple(fig.layout.yaxis.range) == (1, 0)
    data = xv.data.treemap_share(PANEL, "output")
    assert any(str(data.n_units) in a.text for a in fig.layout.annotations)
