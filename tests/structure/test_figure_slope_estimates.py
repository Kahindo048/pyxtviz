"""The figure ``slope_estimates``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("slope_estimates")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 3)
    assert spec.relies_on == ("slope_heterogeneity",) and spec.default_sample == 40


def test_there_is_a_dot_and_a_bar_per_unit_and_a_line_at_the_common_slope() -> None:
    ax = xv.slope_estimates(PANEL, "income", "growth")
    result = data.slope_estimates(PANEL, "income", "growth")
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    spans = np.array([(s[0, 0], s[1, 0]) for s in bars.get_segments()])
    np.testing.assert_allclose(spans, np.c_[result.low, result.high])
    (dots,) = [c for c in ax.collections if not isinstance(c, LineCollection)]
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 0], result.slope)
    (line,) = ax.lines
    assert line.get_xdata()[0] == pytest.approx(result.common)


def test_the_units_whose_interval_misses_the_common_slope_are_in_the_second_colour() -> None:
    ax = xv.slope_estimates(PANEL, "income", "growth")
    result = data.slope_estimates(PANEL, "income", "growth")
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    colours = [matplotlib.colors.to_hex(c) for c in bars.get_colors()]
    assert len(set(colours)) == (2 if result.differs.any() else 1)
    assert [c != colours[0] for c in colours].count(True) in (
        0,
        int(result.differs.sum()),
        int((~result.differs).sum()),
    )


def test_the_rows_are_named_the_largest_slope_on_top() -> None:
    ax = xv.slope_estimates(PANEL, "income", "growth")
    result = data.slope_estimates(PANEL, "income", "growth")
    assert [t.get_text() for t in ax.get_yticklabels()] == list(result.labels)
    low, high = ax.get_ylim()
    assert low > high


def test_the_note_and_the_axes_are_named_and_a_highlighted_unit_is_bold() -> None:
    ax = xv.slope_estimates(PANEL, "income", "growth", highlight=["C03"])
    result = data.slope_estimates(PANEL, "income", "growth", highlight=["C03"])
    assert ax.get_xlabel() == "Slope of growth on income"
    assert ax.get_title() == "Slope of growth on income in each unit"
    assert ax.get_title(loc="right") == "40 of 60 units (seed 0)"
    (note,) = [t.get_text() for t in ax.texts]
    assert note.startswith(f"line: common (within) slope {result.common:.3g}")
    assert [t.get_text() for t in ax.get_yticklabels() if t.get_fontweight() == "bold"] == ["C03"]


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.slope_estimates(PANEL, "income", "growth", lang="fr")
    assert ax.get_xlabel() == "Pente de growth sur income"
    assert "pente commune" in ax.texts[0].get_text()
    assert xv.slope_estimates(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.slope_estimates(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.slope_estimates(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.slope_estimates(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.slope_estimates(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
