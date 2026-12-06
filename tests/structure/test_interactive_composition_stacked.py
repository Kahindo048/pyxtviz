"""The interactive figure ``composition_stacked``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_stacked_area_per_group_with_its_part() -> None:
    fig = xv.interactive.composition_stacked(PANEL, "output", by="region")
    data = xv.data.composition_stacked(PANEL, "output", by="region")
    assert len(fig.data) == len(data.labels)
    assert all(t.stackgroup == "one" for t in fig.data)
    for trace, part in zip(fig.data, np.nan_to_num(data.parts), strict=True):
        np.testing.assert_allclose(trace.y, part)


def test_a_share_runs_from_0_to_1_and_a_total_starts_at_0() -> None:
    share = xv.interactive.composition_stacked(PANEL, "output", by="region", share=True)
    total = xv.interactive.composition_stacked(PANEL, "output", by="region", share=False)
    assert tuple(share.layout.yaxis.range) == (0, 1)
    assert total.layout.yaxis.rangemode == "tozero"
    assert share.layout.yaxis.title.text != total.layout.yaxis.title.text


def test_the_key_is_in_the_order_of_the_stack_and_names_the_groups() -> None:
    fig = xv.interactive.composition_stacked(PANEL, "output", by="region")
    assert fig.layout.showlegend is True and fig.layout.legend.traceorder == "reversed"
    assert len({t.name for t in fig.data}) == len(fig.data)


def test_a_theme_with_hatches_gives_the_areas_a_pattern() -> None:
    plain = xv.interactive.composition_stacked(PANEL, "output", by="region", theme="paper")
    hatched = xv.interactive.composition_stacked(PANEL, "output", by="region", theme="accessible")
    assert all(t.fillpattern.shape is None for t in plain.data)
    assert any(t.fillpattern.shape for t in hatched.data)
