"""The figure ``corr_over_time``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("corr_over_time")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 2)
    assert spec.gallery[0].args == ("income", "growth")


def test_a_dot_per_period_at_its_correlation_with_a_bar_for_its_interval() -> None:
    ax = xv.corr_over_time(PANEL, "income", "growth")
    result = data.corr_over_time(PANEL, "income", "growth")
    (dots,) = [c for c in ax.collections if not isinstance(c, LineCollection)]
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 1], result.r)
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 0], result.positions + 2000)
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    spans = np.array([s[:, 1] for s in bars.get_segments()])
    np.testing.assert_allclose(spans[:, 0], result.low)
    np.testing.assert_allclose(spans[:, 1], result.high)


def test_the_lines_mark_zero_and_the_correlation_of_all_the_rows() -> None:
    ax = xv.corr_over_time(PANEL, "income", "growth")
    result = data.corr_over_time(PANEL, "income", "growth")
    zero = [
        line
        for line in ax.lines
        if line.get_linestyle() == "-" and list(line.get_ydata()) == [0, 0]
    ]
    dotted = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert len(zero) == 1 and dotted[0].get_ydata()[0] == pytest.approx(result.overall)
    assert ax.get_ylim() == (-1.05, 1.05)


def test_the_axes_are_named_and_the_note_gives_the_overall_correlation() -> None:
    ax = xv.corr_over_time(PANEL, "income", "growth", level=0.9)
    result = data.corr_over_time(PANEL, "income", "growth", level=0.9)
    assert ax.get_ylabel() == "Correlation" and ax.get_xlabel() == "year"
    assert ax.get_title() == "Correlation of income and growth in each period"
    assert [t.get_text() for t in ax.texts] == [
        f"dotted: all rows together {result.overall:.2f}; bars: 90 % intervals"
    ]


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.corr_over_time(PANEL, "income", "growth", lang="fr")
    assert ax.get_ylabel() == "Corrélation"
    assert ax.get_title() == "Corrélation de income et growth dans chaque période"
    assert xv.corr_over_time(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.corr_over_time(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.corr_over_time(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.corr_over_time(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.corr_over_time(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
