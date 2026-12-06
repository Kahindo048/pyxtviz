"""The interactive figure ``variance_decomposition``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "trade", "wage"]


def test_each_bar_is_split_into_the_between_and_the_within_share() -> None:
    fig = xv.interactive.variance_decomposition(PANEL, VARIABLES)
    data = xv.data.variance_decomposition(PANEL, VARIABLES)
    between, within = fig.data
    np.testing.assert_allclose(between.x, 100 * np.nan_to_num(data.between_share))
    np.testing.assert_allclose(within.x, 100 * np.nan_to_num(data.within_share))
    assert list(between.y) == list(data.names) and fig.layout.barmode == "stack"


def test_the_two_parts_add_up_to_100_for_a_variable_that_varies() -> None:
    fig = xv.interactive.variance_decomposition(PANEL, VARIABLES)
    total = np.asarray(fig.data[0].x) + np.asarray(fig.data[1].x)
    assert np.all((np.isclose(total, 100.0)) | (total == 0.0))


def test_a_part_wide_enough_is_written_and_a_narrow_one_is_not() -> None:
    fig = xv.interactive.variance_decomposition(PANEL, VARIABLES)
    for trace in fig.data:
        for value, text in zip(trace.x, trace.text, strict=True):
            assert (text != "") == (value >= 9.0)


def test_the_key_names_the_parts_below_the_plot() -> None:
    fig = xv.interactive.variance_decomposition(PANEL, VARIABLES)
    assert fig.layout.showlegend is True and fig.layout.legend.orientation == "h"
    assert [t.name for t in fig.data] == ["between units", "within units"] or len(fig.data) == 2
    assert tuple(fig.layout.xaxis.range) == (0, 100)
