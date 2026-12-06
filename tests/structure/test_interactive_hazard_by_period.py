"""The interactive figure ``hazard_by_period``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_entry_and_the_exit_rates_are_two_lines_with_markers() -> None:
    fig = xv.interactive.hazard_by_period(PANEL)
    data = xv.data.hazard_by_period(PANEL)
    entry, exit_ = fig.data
    np.testing.assert_allclose(entry.y, data.entry_rate)
    np.testing.assert_allclose(exit_.y, data.exit_rate)
    assert entry.marker.symbol == "circle" and exit_.marker.symbol == "square"
    assert exit_.line.dash == "dash" and entry.name != exit_.name


def test_the_pointer_gives_the_counts_behind_each_rate() -> None:
    fig = xv.interactive.hazard_by_period(PANEL)
    data = xv.data.hazard_by_period(PANEL)
    np.testing.assert_array_equal(fig.data[0].customdata[:, 0], data.entries)
    np.testing.assert_array_equal(fig.data[1].customdata[:, 0], data.exits)
    np.testing.assert_array_equal(fig.data[0].customdata[:, 1], data.active)


def test_the_axis_is_in_percent_starting_from_zero_and_the_lines_are_named_at_their_end() -> None:
    fig = xv.interactive.hazard_by_period(PANEL)
    assert fig.layout.yaxis.tickformat == ".0%" and fig.layout.yaxis.rangemode == "tozero"
    texts = [a.text for a in fig.layout.annotations]
    assert fig.data[0].name in texts and fig.data[1].name in texts


def test_the_note_gives_the_pooled_rates() -> None:
    fig = xv.interactive.hazard_by_period(PANEL)
    data = xv.data.hazard_by_period(PANEL)
    note = next(a.text for a in fig.layout.annotations if a.text not in {t.name for t in fig.data})
    assert f"entries {100 * data.pooled_entry_rate:.1f}%" in note
    assert f"exits {100 * data.pooled_exit_rate:.1f}%" in note
