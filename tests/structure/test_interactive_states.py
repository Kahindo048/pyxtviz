"""The interactive figure ``states``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_map_is_the_state_of_each_unit_in_each_period() -> None:
    fig = xv.interactive.states(PANEL, "regime")
    data = xv.data.states(PANEL, "regime")
    heat = fig.data[0]
    np.testing.assert_array_equal(np.floor(np.asarray(heat.z, dtype=float)), data.grid + 2)
    assert len(heat.y) == data.grid.shape[0] and len(heat.x) == data.grid.shape[1]


def test_the_key_has_one_square_per_state_and_one_for_the_cells_not_observed() -> None:
    fig = xv.interactive.states(PANEL, "regime")
    data = xv.data.states(PANEL, "regime")
    key = [t.name for t in fig.data[1:]]
    assert key[: len(data.states)] == [f"{v:g}" for v in data.states]
    assert key[-1] == "not observed" and fig.layout.showlegend is True


def test_each_colour_of_the_map_is_that_of_its_square_in_the_key() -> None:
    fig = xv.interactive.states(PANEL, "regime")
    scale = fig.data[0].colorscale
    bands = [c for _, c in scale]
    for trace in fig.data[1:3]:
        assert trace.marker.color in bands


def test_the_pointer_says_the_state_in_words() -> None:
    fig = xv.interactive.states(PANEL, "regime")
    meaning = np.asarray(fig.data[0].customdata)
    assert set(np.unique(meaning)) <= {"0", "1", "2", "not observed", "missing"}
    assert "%{customdata}" in fig.data[0].hovertemplate


def test_the_title_counts_the_units_that_change_state() -> None:
    fig = xv.interactive.states(PANEL, "regime")
    data = xv.data.states(PANEL, "regime")
    assert (
        fig.layout.title.text.startswith("regime: ")
        and str(data.n_changing) in fig.layout.title.text
    )


def test_a_variable_with_too_many_states_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.states(PANEL, "growth")
