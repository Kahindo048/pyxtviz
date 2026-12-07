"""The interactive figure ``unitroot_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_is_a_point_at_its_statistic() -> None:
    fig = xv.interactive.unitroot_by_unit(PANEL, "growth")
    data = xv.data.unitroot_by_unit(PANEL, "growth")
    points = [t for t in fig.data if t.mode == "markers" and t.text is not None]
    xs = np.concatenate([np.asarray(t.x) for t in points])
    np.testing.assert_allclose(sorted(xs), sorted(data.statistic))
    assert sorted(n for t in points for n in t.text) == sorted(str(u) for u in data.labels)


def test_the_units_that_reject_are_filled_and_the_others_hollow() -> None:
    fig = xv.interactive.unitroot_by_unit(PANEL, "growth")
    data = xv.data.unitroot_by_unit(PANEL, "growth")
    paper = get_theme("paper")
    rejecting, keeping = [t for t in fig.data if t.mode == "markers"][:2]
    assert rejecting.marker.color != paper.background and keeping.marker.color == paper.background
    assert len(rejecting.x) == int(np.sum(data.rejects))


def test_the_first_unit_is_on_top_and_the_highlighted_unit_is_in_bold() -> None:
    fig = xv.interactive.unitroot_by_unit(PANEL, "growth", highlight=["C03"])
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]
    assert sum("<b>" in t for t in fig.layout.yaxis.ticktext) == 1


def test_the_key_names_the_two_kinds_of_point_and_the_title_counts_the_rejections() -> None:
    fig = xv.interactive.unitroot_by_unit(PANEL, "growth")
    data = xv.data.unitroot_by_unit(PANEL, "growth")
    assert fig.layout.showlegend is True
    assert len([t for t in fig.data if t.name]) == 2
    assert str(data.n_reject) in fig.layout.title.text
    hidden = xv.interactive.unitroot_by_unit(PANEL, "growth", legend=False)
    assert not hidden.layout.showlegend
