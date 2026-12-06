"""The interactive figure ``lines``: what is drawn, compared with the computation (plan M.2.1).

Nothing here looks at pixels: the traces, their values, the labels and the titles of the plotly
figure are read and compared with ``pyxtviz.data.lines`` and with the matplotlib figure.
"""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_it_draws_the_computed_trajectories_and_the_period_mean() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=5, seed=3, highlight=["C03"])
    data = xv.data.lines(PANEL, "growth", sample=5, seed=3, highlight=["C03"])
    assert len(fig.data) == len(data.lines) + 1  # the units and the mean
    for trace, line in zip(fig.data[:-1], data.lines, strict=True):
        positions, values = line.broken()
        np.testing.assert_allclose(np.asarray(trace.y, dtype=float), values, equal_nan=True)
        assert trace.name == str(line.label) and len(trace.x) == len(positions)
    np.testing.assert_allclose(np.asarray(fig.data[-1].y, dtype=float), data.mean_values)
    assert fig.data[-1].line.dash == "dash"


def test_it_draws_the_same_lines_as_the_matplotlib_figure() -> None:
    options = {"sample": 6, "seed": 2, "highlight": ["C05", "C09"]}
    fig = xv.interactive.lines(PANEL, "growth", **options)
    mpl = xv.lines(PANEL, "growth", **options)
    drawn = mpl.axes[0].lines
    assert len(fig.data) == len(drawn)
    for trace, line in zip(fig.data, drawn, strict=True):
        np.testing.assert_allclose(
            np.asarray(trace.y, dtype=float), line.get_ydata().astype(float), equal_nan=True
        )
    assert fig.layout.xaxis.title.text == mpl.axes[0].get_xlabel() == "year"
    assert fig.layout.yaxis.title.text == mpl.axes[0].get_ylabel() == "growth"


def test_a_highlighted_unit_is_in_colour_and_named_the_others_are_grey() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=5, highlight=["C03", "C17"], mean=False)
    grey_of_the_theme = get_theme("paper").grey
    coloured = {t.name: t.line.color for t in fig.data if t.line.color != grey_of_the_theme}
    assert set(coloured) == {"C03", "C17"} and len(set(coloured.values())) == 2
    named = {a.text for a in fig.layout.annotations}
    assert {"C03", "C17"} <= named
    grey = [t for t in fig.data if t.name not in coloured]
    assert grey and all(t.opacity == 0.55 for t in grey)


def test_a_unit_that_skips_a_period_is_not_joined_across_the_gap() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=30, mean=False)
    gaps = [t for t in fig.data if np.isnan(np.asarray(t.y, dtype=float)).any()]
    assert gaps, "the panel has holes, so some line must be cut"
    assert all(not t.connectgaps for t in gaps)


def test_the_mean_is_that_of_all_the_units_and_can_be_left_out() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=4)
    assert fig.data[-1].name == "mean of all units"
    french = xv.interactive.lines(PANEL, "growth", sample=4, lang="fr")
    assert french.data[-1].name == "moyenne de toutes les unités"
    assert len(xv.interactive.lines(PANEL, "growth", sample=4, mean=False).data) == 4


def test_the_note_says_how_many_units_are_drawn_and_with_which_seed() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=7, seed=5)
    assert "7 of 30 units (seed 5)" in [a.text for a in fig.layout.annotations]
    everything = xv.interactive.lines(PANEL, "growth", sample=30)
    assert not [a for a in everything.layout.annotations if "units" in a.text]


def test_each_trace_names_its_unit_and_shows_the_value_when_the_pointer_is_over_it() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=3)
    assert all("%{y" in t.hovertemplate and "%{fullData.name}" in t.hovertemplate for t in fig.data)


def test_the_legend_is_off_unless_asked_for_and_then_lists_each_line() -> None:
    assert not any(t.showlegend for t in xv.interactive.lines(PANEL, "growth", sample=3).data)
    fig = xv.interactive.lines(PANEL, "growth", sample=3, legend=True)
    assert all(t.showlegend for t in fig.data) and fig.layout.showlegend is True


def test_panels_draw_one_small_panel_per_unit_on_shared_axes() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=6, seed=1, panels=True)
    assert len(fig.data) == 6 and not any(t.showlegend for t in fig.data)
    titles = [a.text for a in fig.layout.annotations if a.text.startswith("C")]
    assert titles == [t.name for t in fig.data]  # each panel is titled with its unit
    for letter in ("x", "y"):  # every panel is on the scale of one of them
        masters = {fig.layout[f"{letter}axis{i or ''}"].matches for i in range(1, 9)}
        masters.discard(None)
        assert len(masters) == 1
    assert fig.layout.yaxis.title.text == "growth"


def test_the_time_axis_is_the_dates_of_a_dated_panel_and_the_years_otherwise() -> None:
    fig = xv.interactive.lines(PANEL, "growth", sample=2, mean=False)
    assert np.asarray(fig.data[0].x).dtype.kind in "iu"
    assert set(np.asarray(fig.data[0].x).tolist()) <= set(range(2000, 2010))
    window = xv.interactive.lines(PANEL, "growth", sample=2, mean=False, time=(2003, 2005))
    assert set(np.asarray(window.data[0].x).tolist()) <= {2003, 2004, 2005}


def test_a_period_window_and_the_choice_of_units_are_those_of_the_computation() -> None:
    fig = xv.interactive.lines(PANEL, "growth", units="most_varying", sample=3, mean=False)
    data = xv.data.lines(PANEL, "growth", units="most_varying", sample=3)
    assert [t.name for t in fig.data] == [str(line.label) for line in data.lines]
