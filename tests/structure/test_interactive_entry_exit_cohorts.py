"""The interactive figure ``entry_exit_cohorts``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_map_is_the_share_of_each_cohort_still_observed() -> None:
    fig = xv.interactive.entry_exit_cohorts(PANEL)
    data = xv.data.entry_exit_cohorts(PANEL)
    heat = fig.data[0]
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.share, equal_nan=True)
    assert (heat.zmin, heat.zmax) == (0, 1) and len(heat.y) == data.share.shape[0]
    assert len(heat.x) == data.share.shape[1]


def test_the_bars_are_the_entries_up_and_the_exits_down_on_the_same_periods() -> None:
    fig = xv.interactive.entry_exit_cohorts(PANEL)
    data = xv.data.entry_exit_cohorts(PANEL)
    entries, exits = fig.data[1], fig.data[2]
    np.testing.assert_array_equal(entries.y, data.entries)
    np.testing.assert_array_equal(exits.y, -data.exits)
    assert list(entries.x) == list(fig.data[0].x) and fig.layout.barmode == "relative"


def test_each_cohort_says_how_many_units_it_has_and_the_note_gives_the_totals() -> None:
    fig = xv.interactive.entry_exit_cohorts(PANEL)
    data = xv.data.entry_exit_cohorts(PANEL)
    assert str(int(data.size[0])) in fig.data[0].y[0]
    assert any(
        str(data.n_initial) in a.text and str(data.n_units) in a.text
        for a in fig.layout.annotations
    )


def test_the_two_panels_share_the_periods_and_the_first_cohort_is_on_top() -> None:
    fig = xv.interactive.entry_exit_cohorts(PANEL)
    assert fig.layout.yaxis.autorange == "reversed"
    assert fig.layout.xaxis2.matches == "x" or fig.layout.xaxis.matches == "x2"
    assert {"enter", "leave"} <= {a.text for a in fig.layout.annotations}
