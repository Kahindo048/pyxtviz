"""The interactive figure ``unit_dendrogram``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_branches_are_drawn_by_cluster_and_the_joins_above_the_cut_are_grey() -> None:
    fig = xv.interactive.unit_dendrogram(PANEL, "growth", k=3)
    data = xv.data.unit_dendrogram(PANEL, "growth", k=3)
    names = {t.text[0] for t in fig.data}
    assert names <= {"cluster 1", "cluster 2", "cluster 3", "joined above the cut"}
    assert "joined above the cut" in names
    joins = next(t for t in fig.data if t.text[0] == "joined above the cut")
    assert joins.line.color == get_theme("paper").muted
    assert data.k == 3


def test_every_branch_of_the_linkage_is_drawn_once() -> None:
    fig = xv.interactive.unit_dendrogram(PANEL, "growth", k=3)
    data = xv.data.unit_dendrogram(PANEL, "growth", k=3)
    drawn = sum(len([v for v in t.x if v is None]) for t in fig.data)
    assert drawn == data.dcoord.shape[0]


def test_the_cut_is_a_dashed_line_and_the_first_unit_is_on_top() -> None:
    fig = xv.interactive.unit_dendrogram(PANEL, "growth", k=3)
    data = xv.data.unit_dendrogram(PANEL, "growth", k=3)
    assert [(s.x0, s.line.dash) for s in fig.layout.shapes] == [(pytest.approx(data.cut), "dash")]
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]


def test_the_units_are_named_in_the_colour_of_their_cluster_and_the_highlighted_in_bold() -> None:
    fig = xv.interactive.unit_dendrogram(PANEL, "growth", k=3, highlight=["C03"])
    ticks = list(fig.layout.yaxis.ticktext)
    assert len(ticks) == 30
    assert [t for t in ticks if "<b>" in t] and all("color:" in t for t in ticks)
    assert sum("<b>" in t for t in ticks) == 1
