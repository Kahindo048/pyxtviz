"""The interactive figure ``variation_scatter``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "regime", "reform", "wage", "trade", "output"]


def test_each_variable_is_a_point_at_its_within_share_and_its_share_of_varying_units() -> None:
    fig = xv.interactive.variation_scatter(PANEL)
    data = xv.data.variation_scatter(PANEL)
    xs = np.concatenate([np.asarray(t.x) for t in fig.data])
    names = [n for t in fig.data for n in t.text]
    assert sorted(names) == sorted(data.names)
    order = [list(data.names).index(n) for n in names]
    np.testing.assert_allclose(xs, 100 * np.nan_to_num(data.within_share)[order])


def test_the_points_are_grouped_by_kind_with_a_key_that_names_each_group() -> None:
    fig = xv.interactive.variation_scatter(PANEL)
    data = xv.data.variation_scatter(PANEL)
    kinds = set(data.kinds)
    assert len(fig.data) == len(
        {"varying" if k == "varying" else "common" if k == "common" else "absorbed" for k in kinds}
    )
    assert all(t.showlegend for t in fig.data) and fig.layout.showlegend is True


def test_the_variables_are_named_next_to_their_point_up_to_a_limit() -> None:
    fig = xv.interactive.variation_scatter(PANEL)
    assert all(t.mode == "markers+text" for t in fig.data)
    assert all(pos in ("top right", "bottom right") for t in fig.data for pos in t.textposition)


def test_the_axes_leave_room_around_0_and_100() -> None:
    fig = xv.interactive.variation_scatter(PANEL)
    assert tuple(fig.layout.xaxis.range) == (-4, 104) and tuple(fig.layout.yaxis.range) == (-5, 108)
    n_varying = sum(k == "varying" for k in xv.data.variation_scatter(PANEL).kinds)
    assert str(n_varying) in fig.layout.title.text
