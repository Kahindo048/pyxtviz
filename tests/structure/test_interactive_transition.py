"""The interactive figure ``transition``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_map_is_the_matrix_of_percentages_of_the_computation() -> None:
    fig = xv.interactive.transition(PANEL, "regime")
    data = xv.data.transition(PANEL, "regime")
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.percent)
    assert list(heat.x) == [f"{v:g}" for v in data.to_values]
    assert list(heat.y) == [f"{v:g}" for v in data.from_values]
    assert (heat.zmin, heat.zmax) == (0, 100)


def test_each_cell_says_its_percentage_and_each_row_adds_up_to_100() -> None:
    (heat,) = xv.interactive.transition(PANEL, "regime").data
    assert heat.text[0][0] == f"{heat.z[0][0]:.1f}"
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float).sum(axis=1), 100.0)


def test_the_axes_say_the_earlier_and_the_next_value_and_the_note_counts_the_transitions() -> None:
    fig = xv.interactive.transition(PANEL, "regime")
    data = xv.data.transition(PANEL, "regime")
    assert fig.layout.xaxis.title.text == "Value at the next observation"
    assert fig.layout.yaxis.title.text == "Value at the earlier observation"
    assert any(str(data.n_trans) in a.text for a in fig.layout.annotations)
    assert fig.layout.yaxis.autorange == "reversed"


def test_the_gaps_option_is_that_of_the_computation() -> None:
    strict = xv.data.transition(PANEL, "regime", gaps="strict")
    bridge = xv.data.transition(PANEL, "regime", gaps="bridge")
    assert xv.interactive.transition(PANEL, "regime", gaps="strict").data[0].z is not None
    assert strict.n_trans <= bridge.n_trans
