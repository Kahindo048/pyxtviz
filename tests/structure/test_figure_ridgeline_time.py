"""The figure ``ridgeline_time``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 10, drop=0.1, seed=4)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("ridgeline_time")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 2)
    assert spec.gallery[0].args == ("growth",)


def test_there_is_a_filled_ridge_per_period_under_its_density() -> None:
    ax = xv.ridgeline_time(PANEL, "growth")
    result = data.ridgeline_time(PANEL, "growth")
    ridges = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert len(ridges) == result.positions.size == 10
    scale = 2.2 / result.density.max()
    for i, ridge in enumerate(ridges):
        heights = ridge.get_paths()[0].vertices[:, 1]
        assert heights.min() == pytest.approx(-i)  # the baseline of the ridge
        assert heights.max() == pytest.approx(-i + scale * result.density[i].max())


def test_the_periods_are_named_on_the_left_the_earliest_on_top() -> None:
    ax = xv.ridgeline_time(PANEL, "growth")
    assert [t.get_text() for t in ax.get_yticklabels()] == [str(y) for y in range(2000, 2010)]
    assert list(ax.get_yticks()) == [-float(i) for i in range(10)]
    assert ax.get_xlabel() == "growth" and ax.get_ylabel() == "year"


def test_a_tick_marks_the_median_of_each_period() -> None:
    ax = xv.ridgeline_time(PANEL, "growth")
    result = data.ridgeline_time(PANEL, "growth")
    ticks = [
        line
        for line in ax.lines
        if len(line.get_xdata()) == 2 and line.get_xdata()[0] == line.get_xdata()[1]
    ]
    np.testing.assert_allclose([t.get_xdata()[0] for t in ticks], result.median)


def test_the_note_gives_the_periods_drawn_and_the_smoothing() -> None:
    ax = xv.ridgeline_time(PANEL, "growth")
    result = data.ridgeline_time(PANEL, "growth")
    notes = [t.get_text() for t in ax.texts]
    assert notes == [f"10 of 10 periods drawn; tick: median; smoothing {result.bandwidth:.2g}"]


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.ridgeline_time(PANEL, "growth", lang="fr")
    assert ax.get_title() == "growth : distribution par période"
    assert "périodes sur" in ax.texts[0].get_text()
    assert xv.ridgeline_time(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.ridgeline_time(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.ridgeline_time(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.ridgeline_time(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
