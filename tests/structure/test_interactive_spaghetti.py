"""The interactive figure ``spaghetti``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_the_grey_units_are_one_single_trace_cut_between_the_units() -> None:
    fig = xv.interactive.spaghetti(PANEL, "growth", highlight=["C03", "C17"])
    grey = fig.data[0]
    data = xv.data.spaghetti(PANEL, "growth", highlight=["C03", "C17"])
    assert len(set(grey.text) - {None}) == len(data.lines) - 2  # every unit but the two in colour
    assert grey.x.count(None) == len(data.lines) - 2  # one cut per unit
    values = np.array([np.nan if v is None else v for v in grey.y], dtype=float)
    expected = np.concatenate(
        [[*line.broken()[1], np.nan] for line in data.lines if line.label not in ("C03", "C17")]
    )
    np.testing.assert_allclose(values, expected, equal_nan=True)


def test_the_median_and_the_quartiles_are_those_of_the_computation() -> None:
    fig = xv.interactive.spaghetti(PANEL, "growth")
    data = xv.data.spaghetti(PANEL, "growth")
    upper, lower, median = fig.data[1:4]
    np.testing.assert_allclose(upper.y, data.q3)
    np.testing.assert_allclose(lower.y, data.q1)
    assert lower.fill == "tonexty"
    np.testing.assert_allclose(median.y, data.median)
    assert median.name == "median and quartiles of all units"


def test_a_highlighted_unit_is_in_colour_with_its_name_and_the_grey_ones_have_no_legend() -> None:
    fig = xv.interactive.spaghetti(PANEL, "growth", highlight=["C03", "C17"])
    coloured = {t.name: t.line.color for t in fig.data[4:]}
    assert set(coloured) == {"C03", "C17"} and len(set(coloured.values())) == 2
    assert {"C03", "C17"} <= {a.text for a in fig.layout.annotations}
    assert not any(t.showlegend for t in fig.data)


def test_the_pointer_gives_the_name_of_the_unit_on_a_grey_line() -> None:
    grey = xv.interactive.spaghetti(PANEL, "growth").data[0]
    assert "%{text}" in grey.hovertemplate and grey.connectgaps is False


def test_a_large_panel_is_drawn_by_webgl_and_says_which_sample_it_took() -> None:
    big = synthetic_panel(500, 50)
    fig = xv.interactive.spaghetti(big, "growth", sample=450, seed=4)
    assert fig.data[0].type == "scattergl"
    assert "450 of 500 units (seed 4)" in [a.text for a in fig.layout.annotations]
    small = xv.interactive.spaghetti(PANEL, "growth")
    assert small.data[0].type == "scatter"
