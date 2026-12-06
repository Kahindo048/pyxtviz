"""The interactive figure ``top_bottom``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_table_has_n_rows_at_the_top_and_n_at_the_bottom_for_every_period() -> None:
    fig = xv.interactive.top_bottom(PANEL, "output", n=3)
    data = xv.data.top_bottom(PANEL, "output", n=3)
    (table,) = fig.data
    m = data.positions.size
    assert len(table.x) == len(table.text) == 2 * 3 * m
    assert sorted(set(table.y)) == [0, 1, 2, 4, 5, 6]  # a gap row between the two parts


def test_each_cell_says_the_unit_and_its_value() -> None:
    fig = xv.interactive.top_bottom(PANEL, "output", n=3)
    data = xv.data.top_bottom(PANEL, "output", n=3)
    (table,) = fig.data
    first = int(data.top_code[0, 0])
    expected = f"{data.unit_labels[first]}  {data.top_value[0, 0]:.3g}"
    assert expected in table.text[0]
    assert table.customdata[0][3] == "top" and table.customdata[-1][3] == "bottom"


def test_the_units_that_come_back_are_in_bold_and_in_colour() -> None:
    fig = xv.interactive.top_bottom(PANEL, "output", n=3)
    (table,) = fig.data
    bold = [i for i, t in enumerate(table.text) if t.startswith("<b>")]
    assert bold
    assert len({table.textfont.color[i] for i in bold}) >= 1
    assert all(
        table.textfont.color[i] == get_theme("paper").muted
        for i, t in enumerate(table.text)
        if not t.startswith("<b>")
    )


def test_the_periods_are_on_top_and_the_two_parts_are_named_on_the_left() -> None:
    fig = xv.interactive.top_bottom(PANEL, "output", n=3)
    data = xv.data.top_bottom(PANEL, "output", n=3)
    assert fig.layout.xaxis.side == "top"
    assert list(fig.layout.xaxis.ticktext) == [
        str(p) for p in PANEL.calendar.labels(data.positions)
    ]
    assert len(fig.layout.yaxis.ticktext) == 2 and tuple(fig.layout.yaxis.range)[0] > 0
