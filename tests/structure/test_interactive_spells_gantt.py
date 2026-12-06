"""The interactive figure ``spells_gantt``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_spell_is_a_filled_bar_on_the_row_of_its_unit() -> None:
    fig = xv.interactive.spells_gantt(PANEL, "reform")
    data = xv.data.spells_gantt(PANEL, "reform")
    bars = fig.data[0]
    assert bars.fill == "toself" and bars.x.count(None) == data.spell_row.size
    ys = [v for v in bars.y if v is not None]
    for i, row in enumerate(data.spell_row):
        assert ys[5 * i] == pytest.approx(row - 0.35) and ys[5 * i + 2] == pytest.approx(row + 0.35)


def test_a_bar_runs_from_the_first_to_the_end_of_the_last_period_of_the_spell() -> None:
    fig = xv.interactive.spells_gantt(PANEL, "reform")
    data = xv.data.spells_gantt(PANEL, "reform")
    xs = [v for v in fig.data[0].x if v is not None]
    for i in range(data.spell_row.size):
        left, right = xs[5 * i], xs[5 * i + 1]
        assert right - left == data.spell_length[i]
        assert (
            left == data.spell_start[i] + 1999
            or left == PANEL.calendar.values([data.spell_start[i]])[0]
        )


def test_the_pointer_gives_the_unit_and_the_length_of_each_spell() -> None:
    fig = xv.interactive.spells_gantt(PANEL, "reform")
    data = xv.data.spells_gantt(PANEL, "reform")
    hover = fig.data[-1]
    assert len(hover.x) == data.spell_row.size and hover.marker.opacity == 0
    assert f"{data.spell_length[0]} periods" in hover.text[0]


def test_the_highlighted_units_are_in_their_own_colour_and_the_first_unit_on_top() -> None:
    fig = xv.interactive.spells_gantt(PANEL, "reform", highlight=["C03"])
    fills = [t for t in fig.data if t.fill == "toself"]
    assert len(fills) == 2 and fills[0].fillcolor != fills[1].fillcolor
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]


def test_a_state_that_is_not_a_value_of_the_variable_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.spells_gantt(PANEL, "reform", state=7)
