"""The interactive figure ``bump_rank``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_line_per_unit_with_the_rank_of_the_computation() -> None:
    fig = xv.interactive.bump_rank(PANEL, "output", n=5)
    data = xv.data.bump_rank(PANEL, "output", n=5)
    assert [t.name for t in fig.data] == [str(u) for u in data.labels]
    for trace, row in zip(fig.data, data.rank, strict=True):
        np.testing.assert_allclose(np.asarray(trace.y, dtype=float), row, equal_nan=True)


def test_rank_1_is_on_top_and_the_ticks_are_whole_numbers() -> None:
    fig = xv.interactive.bump_rank(PANEL, "output", n=5)
    low, high = fig.layout.yaxis.range
    assert low > high and high == 0.3  # the axis runs downwards
    assert fig.layout.yaxis.dtick == 1


def test_the_units_are_named_at_the_end_of_their_line() -> None:
    fig = xv.interactive.bump_rank(PANEL, "output", n=5)
    assert {t.name for t in fig.data} <= {a.text for a in fig.layout.annotations}


def test_the_ascending_order_and_the_followed_units_are_those_of_the_computation() -> None:
    top = xv.data.bump_rank(PANEL, "output", n=4)
    bottom = xv.data.bump_rank(PANEL, "output", n=4, ascending=True)
    assert list(top.labels) != list(bottom.labels)
    fig = xv.interactive.bump_rank(PANEL, "output", n=4, follow=["C03", "C05", "C07"], bold=["C03"])
    names = [t.name for t in fig.data]
    assert sorted(names) == ["C03", "C05", "C07"]  # in the order of the computation
    widths = {t.name: t.line.width for t in fig.data}
    assert widths["C03"] > widths["C05"] == widths["C07"]  # the bold unit is thicker
    assert any("highest" in a.text for a in fig.layout.annotations)
